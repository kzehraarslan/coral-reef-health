"""Spawn-safe work entry point; only internal paths cross the process boundary."""

from multiprocessing.connection import Connection
from pathlib import Path

from coral_reef.api.contracts import ImageRequestError


def process_image(
    source: str,
    output: str,
    media_type: str,
    max_pixels: int,
    wb_strength: float | None,
    channel: Connection,
    *,
    adaptive_model_path: str | None = None,
    classifier_model_path: str | None = None,
    bhd_classifier: bool = False,
    gradcam: bool = False,
) -> None:
    try:
        # Heavy imports and decoding remain inside the killable worker.
        import cv2

        from coral_reef.api.imaging import decode_image
        from coral_reef.preprocessing.pipeline import (
            PreprocessingConfig,
            preprocess_underwater,
        )
        from coral_reef.workspace import encode_png

        cv2.setNumThreads(1)
        image = decode_image(Path(source), media_type, max_pixels)
        height, width = image.shape[:2]
        if classifier_model_path is not None:
            from dataclasses import asdict

            try:
                import torch

                from coral_reef.classification.inference import load_classifier

                torch.set_num_threads(1)
                if bhd_classifier:
                    from coral_reef.classification.bhd import load_bhd_classifier

                    classifier = load_bhd_classifier(classifier_model_path)
                else:
                    classifier = load_classifier(classifier_model_path)
            except (ImportError, OSError, ValueError, RuntimeError) as exc:
                raise ImageRequestError(
                    "classifier_unavailable",
                    "Sınıflandırma modeli şu anda kullanılamıyor.",
                    503,
                ) from exc
            if gradcam:
                from coral_reef.classification.bhd import MODEL_ID

                try:
                    label, overlay = classifier.explain(image)
                except ValueError as exc:
                    raise ImageRequestError(
                        "explanation_unavailable",
                        "Bu görüntü için anlamlı bir odak haritası oluşturulamadı.",
                        422,
                    ) from exc
                Path(output).write_bytes(encode_png(overlay))
                height, width = overlay.shape[:2]
                channel.send({"ok": True, "width": width, "height": height,
                              "label": label, "model_id": MODEL_ID})
                return
            result = classifier.predict(image)
            channel.send({"ok": True, "classification": asdict(result)})
            return
        metadata = {}
        if adaptive_model_path is not None:
            from coral_reef.preprocessing.adaptive_selector import (
                enhance_adaptive,
                load_frozen_selector,
            )

            try:
                selector = load_frozen_selector(adaptive_model_path)
            except (OSError, ValueError) as exc:
                raise ImageRequestError(
                    "adaptive_unavailable", "Adaptif model şu anda kullanılamıyor.", 503
                ) from exc
            result = enhance_adaptive(image, selector)
            image = result.image
            metadata = {
                "method": result.method,
                "predicted_delta": result.predicted_delta,
            }
        elif wb_strength is not None:
            image = preprocess_underwater(
                image, PreprocessingConfig(wb_strength=wb_strength)
            )
        Path(output).write_bytes(encode_png(image))
        channel.send({"ok": True, "width": width, "height": height, **metadata})
    except ImageRequestError as exc:
        channel.send(
            {
                "ok": False,
                "code": exc.code,
                "message": exc.message,
                "status": exc.status,
            }
        )
    except Exception as exc:  # noqa: BLE001 -- report worker failures without disclosing internals.
        # No uploaded content, filename, traceback or private paths leave the worker.
        channel.send({"ok": False, "internal": type(exc).__name__})
    finally:
        channel.close()
