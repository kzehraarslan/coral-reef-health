"""Same-origin local API and optional built frontend. No upload persistence."""

import logging
import math
import os
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from coral_reef.api.contracts import SUPPORTED_FORMATS, ImageRequestError, ServiceLimits
from coral_reef.api.service import ProcessingService

logger = logging.getLogger(__name__)
LOCAL_ORIGINS = {
    f"http://{host}:{port}"
    for host in ("127.0.0.1", "localhost")
    for port in (5173, 8000)
}


def create_app(
    limits: ServiceLimits | None = None,
    service: ProcessingService | None = None,
    frontend: Path | None = None,
) -> FastAPI:
    render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
    allowed_hosts = ["127.0.0.1", "localhost", "[::1]"]
    allowed_origins = set(LOCAL_ORIGINS)
    if render_host:
        allowed_hosts.append(render_host)
        allowed_origins.add(f"https://{render_host}")
    limits = limits or (
        ServiceLimits(
            max_upload_bytes=8 * 1024 * 1024,
            max_pixels=2_000_000,
            upload_seconds=20,
            processing_seconds=45,
        )
        if render_host
        else ServiceLimits()
    )
    service = service or ProcessingService(limits)
    application = FastAPI(
        title="AquaEnhance API", docs_url=None, redoc_url=None, openapi_url=None
    )
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)
    application.state.processing_service = service

    def error_response(error: ImageRequestError, request_id: str) -> JSONResponse:
        headers = {"Cache-Control": "no-store", "X-Request-ID": request_id}
        if error.status == 429:
            headers["Retry-After"] = "1"
        return JSONResponse(
            {
                "error": {
                    "code": error.code,
                    "message": error.message,
                    "request_id": request_id,
                }
            },
            status_code=error.status,
            headers=headers,
        )

    @application.middleware("http")
    async def protect_requests(request: Request, call_next):
        request_id = uuid.uuid4().hex
        try:
            if request.url.path.startswith("/api/"):
                origin = request.headers.get("origin")
                if origin is not None and origin not in allowed_origins:
                    raise ImageRequestError("origin", "Bu isteğe izin verilmiyor.", 403)
                if request.method == "POST":
                    size = request.headers.get("content-length")
                    if size is not None:
                        try:
                            parsed = int(size)
                        except ValueError:
                            parsed = -1
                        if parsed < 0:
                            raise ImageRequestError(
                                "content_length", "Geçersiz dosya boyutu.", 400
                            )
                        if parsed > limits.max_upload_bytes:
                            raise ImageRequestError(
                                "upload_limit",
                                f"Dosya en fazla {limits.max_upload_bytes / (1024 * 1024):g} MiB olabilir.",
                                413,
                            )
            request.state.request_id = request_id
            response = await call_next(request)
        except ImageRequestError as exc:
            response = error_response(exc, request_id)
        except Exception as exc:  # noqa: BLE001 -- safe HTTP boundary, with internal logging.
            logger.error("Request %s failed (%s)", request_id, type(exc).__name__)
            response = error_response(
                ImageRequestError(
                    "internal", "İşlem tamamlanamadı. Lütfen yeniden deneyin.", 500
                ),
                request_id,
            )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Request-ID"] = request_id
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        )
        return response

    @application.exception_handler(ImageRequestError)
    async def image_error(request: Request, exc: ImageRequestError):
        return error_response(exc, request.state.request_id)

    @application.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return error_response(
            ImageRequestError(
                "request", "İstek bulunamadı veya desteklenmiyor.", exc.status_code
            ),
            request.state.request_id,
        )

    @application.get("/api/health")
    async def health():
        return JSONResponse({"status": "ok"}, headers={"Cache-Control": "no-store"})

    async def image_response(
        request: Request, strength: float | None, *, adaptive: bool = False
    ) -> Response:
        media_type = (
            request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        )
        if media_type not in SUPPORTED_FORMATS:
            raise ImageRequestError(
                "media_type", "Yalnız PNG ve JPEG dosyaları destekleniyor.", 415
            )
        if adaptive:
            payload, width, height, method, delta = await service.run_adaptive(
                request, media_type
            )
        else:
            payload, width, height = await service.run(request, media_type, strength)
        headers = {
            "Cache-Control": "no-store",
            "Content-Disposition": 'attachment; filename="aquaenhance.png"',
            "X-Image-Width": str(width),
            "X-Image-Height": str(height),
        }
        if adaptive:
            headers["X-Enhancement-Method"] = method
            headers["X-Predicted-SSIM-Delta"] = str(delta)
        elif strength is not None:
            headers["X-WB-Strength"] = str(strength)
        return Response(payload, media_type="image/png", headers=headers)

    @application.post("/api/prepare")
    async def prepare(request: Request):
        if request.query_params:
            raise ImageRequestError(
                "parameters", "Desteklenmeyen istek parametresi.", 400
            )
        return await image_response(request, None)

    @application.post("/api/enhance")
    async def enhance(request: Request):
        if (
            set(request.query_params) - {"wb_strength"}
            or len(request.query_params.getlist("wb_strength")) > 1
        ):
            raise ImageRequestError(
                "parameters", "Desteklenmeyen istek parametresi.", 400
            )
        value = request.query_params.get("wb_strength", "0.5")
        try:
            strength = float(value)
        except ValueError as exc:
            raise ImageRequestError(
                "wb_strength", "Beyaz dengesi 0 ile 1 arasında bir sayı olmalı."
            ) from exc
        if not math.isfinite(strength) or not 0 <= strength <= 1:
            raise ImageRequestError(
                "wb_strength", "Beyaz dengesi 0 ile 1 arasında bir sayı olmalı."
            )
        return await image_response(request, strength)

    @application.post("/api/enhance/adaptive")
    async def enhance_adaptive(request: Request):
        if request.query_params:
            raise ImageRequestError(
                "parameters", "Desteklenmeyen istek parametresi.", 400
            )
        return await image_response(request, None, adaptive=True)

    @application.post("/api/classify")
    @application.post("/api/classify/bhd")
    @application.post("/api/classify/bhd/gradcam")
    async def classify(request: Request):
        if request.query_params:
            raise ImageRequestError(
                "parameters", "Desteklenmeyen istek parametresi.", 400
            )
        if render_host:
            raise ImageRequestError(
                "classifier_unavailable",
                "Sınıflandırma modeli şu anda kullanılamıyor.",
                503,
            )
        media_type = (
            request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        )
        if media_type not in SUPPORTED_FORMATS:
            raise ImageRequestError(
                "media_type", "Yalnız PNG ve JPEG dosyaları destekleniyor.", 415
            )
        if request.url.path == "/api/classify/bhd/gradcam":
            payload, result = await service.run_gradcam(request, media_type)
            return Response(payload, media_type="image/png", headers={
                "Cache-Control": "no-store",
                "X-Image-Width": str(result["width"]),
                "X-Image-Height": str(result["height"]),
                "X-Target-Class": result["label"],
                "X-Model-ID": result["model_id"],
            })
        if request.url.path == "/api/classify/bhd":
            result = await service.run_classification(request, media_type, bhd=True)
        else:
            result = await service.run_classification(request, media_type)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

    build = frontend or Path(__file__).resolve().parents[3] / "apps/web/dist"
    if (build / "index.html").is_file():
        application.mount(
            "/assets", StaticFiles(directory=build / "assets"), name="assets"
        )

        @application.get("/")
        async def index():
            return FileResponse(
                build / "index.html", headers={"Cache-Control": "no-cache"}
            )

    return application


app = create_app()
