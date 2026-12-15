"""UI-independent helpers for the local image processing workspace."""

import cv2
import numpy as np

from coral_reef.preprocessing.pipeline import PreprocessingConfig, validate_rgb_image

MAX_IMAGE_PIXELS = 12_000_000
DEFAULT_WB_STRENGTH = PreprocessingConfig().wb_strength


def image_dimensions(image: np.ndarray) -> tuple[int, int]:
    """Return the actual width and height of a valid RGB uint8 image."""
    validate_rgb_image(image)
    return image.shape[1], image.shape[0]


def encode_png(image: np.ndarray) -> bytes:
    """Encode valid RGB uint8 input as lossless PNG without changing it.

    Validation exceptions and unexpected OpenCV failures propagate to callers.
    An encoder that reports failure raises RuntimeError.
    """
    validate_rgb_image(image)
    bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    success, encoded = cv2.imencode(".png", bgr)
    if not success:
        raise RuntimeError("PNG encoding failed.")
    return encoded.tobytes()
