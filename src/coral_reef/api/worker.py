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
        if wb_strength is not None:
            image = preprocess_underwater(
                image, PreprocessingConfig(wb_strength=wb_strength)
            )
        Path(output).write_bytes(encode_png(image))
        channel.send({"ok": True, "width": width, "height": height})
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
