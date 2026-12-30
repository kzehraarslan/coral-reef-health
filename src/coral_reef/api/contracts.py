"""Bounded service configuration and safe, public error definitions."""

from dataclasses import dataclass
from pathlib import Path

SUPPORTED_FORMATS = {"image/png": "PNG", "image/jpeg": "JPEG"}


@dataclass(frozen=True)
class ServiceLimits:
    max_upload_bytes: int = 40 * 1024 * 1024
    max_pixels: int = 12_000_000
    processing_seconds: float = 30.0
    upload_seconds: float = 30.0
    # A single spawned worker bounds simultaneous decode and processing memory.
    max_active_requests: int = 1
    temp_parent: Path | None = None
    # Classification includes PyTorch startup and verified checkpoint loading.
    classification_seconds: float = 60.0


class ImageRequestError(Exception):
    """An intentional rejection with a safe Turkish explanation."""

    def __init__(self, code: str, message: str, status: int = 422):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
