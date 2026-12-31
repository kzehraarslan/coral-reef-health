"""Bounded upload and disposable processing lifecycle."""

import asyncio
import logging
import multiprocessing
import os
import tempfile
import time
from collections.abc import Callable
from functools import partial
from pathlib import Path

from starlette.requests import ClientDisconnect, Request

from coral_reef.api.contracts import ImageRequestError, ServiceLimits
from coral_reef.api.worker import process_image

logger = logging.getLogger(__name__)


class ProcessingService:
    def __init__(self, limits: ServiceLimits, worker: Callable = process_image):
        self.limits = limits
        self.worker = worker
        self.active = 0
        self.adaptive_model_path = os.environ.get("AQUAENHANCE_ADAPTIVE_MODEL_PATH")
        self.classifier_model_path = (
            None
            if os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
            else os.environ.get("AQUAENHANCE_CLASSIFIER_MODEL_PATH")
        )

        self.bhd_model_path = (
            None
            if os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
            else os.environ.get("AQUAENHANCE_BHD_MODEL_PATH")
        )

    async def run(
        self,
        request: Request,
        media_type: str,
        strength: float | None,
    ) -> tuple[bytes, int, int]:
        payload, result = await self._run(request, media_type, strength)
        return payload, result["width"], result["height"]

    async def run_adaptive(
        self, request: Request, media_type: str
    ) -> tuple[bytes, int, int, str, float]:
        if not self.adaptive_model_path:
            raise ImageRequestError(
                "adaptive_unavailable", "Adaptif model şu anda kullanılamıyor.", 503
            )
        payload, result = await self._run(
            request, media_type, None, adaptive_model_path=self.adaptive_model_path
        )
        return (
            payload,
            result["width"],
            result["height"],
            result["method"],
            result["predicted_delta"],
        )

    async def run_classification(
        self, request: Request, media_type: str, *, bhd: bool = False
    ) -> dict:
        model_path = self.bhd_model_path if bhd else self.classifier_model_path
        if not model_path:
            raise ImageRequestError(
                "classifier_unavailable",
                "Sınıflandırma modeli şu anda kullanılamıyor.",
                503,
            )
        _, result = await self._run(
            request,
            media_type,
            None,
            classifier_model_path=model_path,
            bhd_classifier=bhd,
        )
        return result["classification"]

    async def run_gradcam(self, request: Request, media_type: str) -> tuple[bytes, dict]:
        if not self.bhd_model_path:
            raise ImageRequestError(
                "classifier_unavailable", "Sınıflandırma modeli şu anda kullanılamıyor.", 503
            )
        return await self._run(
            request, media_type, None, classifier_model_path=self.bhd_model_path,
            bhd_classifier=True, gradcam=True,
        )

    async def _run(
        self,
        request: Request,
        media_type: str,
        strength: float | None,
        *,
        adaptive_model_path: str | None = None,
        classifier_model_path: str | None = None,
        bhd_classifier: bool = False,
        gradcam: bool = False,
    ) -> tuple[bytes, dict]:
        # No await separates admission from increment on the ASGI event loop.
        if self.active >= self.limits.max_active_requests:
            raise ImageRequestError(
                "busy",
                "İşlem sürüyor. Lütfen kısa bir süre sonra yeniden deneyin.",
                429,
            )
        self.active += 1
        try:
            with tempfile.TemporaryDirectory(
                prefix="aqua-request-", dir=self.limits.temp_parent
            ) as directory:
                source = Path(directory) / "input"
                output = Path(directory) / "output.png"
                await self._receive(request, source)
                result = await self._process(
                    request,
                    source,
                    output,
                    media_type,
                    strength,
                    adaptive_model_path=adaptive_model_path,
                    classifier_model_path=classifier_model_path,
                    bhd_classifier=bhd_classifier,
                    gradcam=gradcam,
                )
                if classifier_model_path is not None and not gradcam:
                    return b"", result
                # A valid RGB8 PNG is bounded by pixel count plus encoding overhead.
                if output.stat().st_size > self.limits.max_pixels * 4 + 1024 * 1024:
                    raise ImageRequestError(
                        "processing_failed",
                        "Görüntü işlenemedi. Lütfen yeniden deneyin.",
                        500,
                    )
                return output.read_bytes(), result
        finally:
            self.active -= 1

    async def _receive(self, request: Request, destination: Path) -> None:
        total = 0
        try:
            async with asyncio.timeout(self.limits.upload_seconds):
                with destination.open("xb") as stream:
                    async for chunk in request.stream():
                        total += len(chunk)
                        if total > self.limits.max_upload_bytes:
                            raise ImageRequestError(
                                "upload_limit",
                                f"Dosya en fazla {self.limits.max_upload_bytes / (1024 * 1024):g} MiB olabilir.",
                                413,
                            )
                        stream.write(chunk)
        except TimeoutError as exc:
            raise ImageRequestError(
                "upload_timeout", "Yükleme zaman aşımına uğradı. Yeniden deneyin.", 408
            ) from exc
        except ClientDisconnect as exc:
            raise ImageRequestError("cancelled", "Yükleme iptal edildi.", 400) from exc
        if total == 0:
            raise ImageRequestError(
                "empty_upload", "Lütfen bir PNG veya JPEG dosyası seçin."
            )

    async def _process(
        self,
        request: Request,
        source: Path,
        output: Path,
        media_type: str,
        strength: float | None,
        *,
        adaptive_model_path: str | None = None,
        classifier_model_path: str | None = None,
        bhd_classifier: bool = False,
        gradcam: bool = False,
    ) -> dict:
        context = multiprocessing.get_context("spawn")
        receive, send = context.Pipe(duplex=False)
        process = context.Process(
            target=(
                partial(
                    self.worker,
                    classifier_model_path=classifier_model_path,
                    bhd_classifier=True,
                    **({'gradcam': True} if gradcam else {}),
                )
                if classifier_model_path is not None and bhd_classifier
                else partial(self.worker, classifier_model_path=classifier_model_path)
                if classifier_model_path is not None
                else partial(self.worker, adaptive_model_path=adaptive_model_path)
                if adaptive_model_path is not None
                else self.worker
            ),
            args=(
                str(source),
                str(output),
                media_type,
                self.limits.max_pixels,
                strength,
                send,
            ),
            daemon=True,
        )

        async def watch_disconnect() -> None:
            # The body is consumed. Wait normally rather than polling a cancelled
            # receive through BaseHTTPMiddleware.
            try:
                while (await request.receive())["type"] != "http.disconnect":
                    pass
            except ClientDisconnect:
                return

        disconnected = asyncio.create_task(watch_disconnect())
        started = False
        try:
            process.start()
            started = True
            send.close()
            is_classification = classifier_model_path is not None
            timeout = (
                self.limits.classification_seconds
                if is_classification
                else self.limits.processing_seconds
            )
            deadline = time.monotonic() + timeout
            while True:
                if disconnected.done():
                    disconnected.result()
                    raise ImageRequestError("cancelled", "İşlem iptal edildi.", 400)
                if receive.poll():
                    break
                if time.monotonic() >= deadline:
                    if is_classification:
                        logger.warning(
                            "Classification worker exceeded %.1f seconds", timeout
                        )
                        raise ImageRequestError(
                            "classification_timeout",
                            "Model yükleme veya analiz zaman aşımına uğradı. Biraz sonra yeniden deneyin.",
                            504,
                        )
                    raise ImageRequestError(
                        "processing_timeout",
                        "İşlem zaman aşımına uğradı. Daha küçük bir görüntü deneyin.",
                        504,
                    )
                # A completed worker may have sent its result after the first poll.
                if not process.is_alive() and not receive.poll():
                    raise ImageRequestError(
                        "processing_failed",
                        "Görüntü işlenemedi. Lütfen yeniden deneyin.",
                        500,
                    )
                await asyncio.sleep(0.02)
            try:
                result = receive.recv()
            except EOFError as exc:
                raise ImageRequestError(
                    "processing_failed",
                    "Görüntü işlenemedi. Lütfen yeniden deneyin.",
                    500,
                ) from exc
            if not result.get("ok"):
                if "internal" in result:
                    logger.error("Image worker failed: %s", result["internal"])
                    raise ImageRequestError(
                        "processing_failed",
                        "Görüntü işlenemedi. Lütfen yeniden deneyin.",
                        500,
                    )
                raise ImageRequestError(
                    result["code"], result["message"], result["status"]
                )
            return result
        finally:
            disconnected.cancel()
            await asyncio.gather(disconnected, return_exceptions=True)
            send.close()
            receive.close()
            if started:
                if process.is_alive():
                    process.terminate()
                # Join off the event loop, including cancellation cleanup.
                await asyncio.to_thread(process.join, 2)
                if process.is_alive():
                    process.kill()
                    await asyncio.to_thread(process.join, 2)
                process.close()
