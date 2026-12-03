"""Classical underwater image enhancement pipeline."""

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class PreprocessingConfig:
    """Parameters from the original BHD experiments."""

    bilateral_d: int = 9
    sigma_color: float = 75.0
    sigma_space: float = 75.0
    wb_strength: float = 0.5
    gamma: float = 0.85
    clahe_clip: float = 2.0
    clahe_grid: tuple[int, int] = (8, 8)


def white_balance(image: np.ndarray, strength: float) -> np.ndarray:
    """Apply partial Gray World color balancing."""
    result = image.copy().astype(np.float32)
    channel_mean = np.mean(result)

    for channel in range(3):
        mean = np.mean(result[:, :, channel])
        correction = channel_mean / (mean + 1e-6)
        result[:, :, channel] *= 1 + strength * (correction - 1)

    return np.clip(result, 0, 255).astype(np.uint8)


def gamma_correction(image: np.ndarray, gamma: float) -> np.ndarray:
    """Apply gamma correction using the original lookup-table method."""
    if gamma <= 0:
        raise ValueError("Gamma must be positive.")

    table = np.array(
        [((i / 255.0) ** gamma) * 255 for i in range(256)],
        dtype=np.uint8,
    )
    return cv2.LUT(image, table)


def clahe_enhancement(
    image: np.ndarray,
    clip_limit: float,
    grid_size: tuple[int, int],
) -> np.ndarray:
    """Apply CLAHE to the luminance channel in LAB color space."""
    lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
    luminance, a, b = cv2.split(lab)

    clahe = cv2.createCLAHE(
        clipLimit=clip_limit,
        tileGridSize=grid_size,
    )

    enhanced = cv2.merge((clahe.apply(luminance), a, b))
    return cv2.cvtColor(enhanced, cv2.COLOR_LAB2RGB)


def preprocess_underwater(
    image: np.ndarray,
    config: PreprocessingConfig | None = None,
) -> np.ndarray:
    """Enhance an RGB uint8 underwater image."""
    if not isinstance(image, np.ndarray):
        raise TypeError("Image must be a NumPy array.")

    if image.ndim != 3 or image.shape[2] != 3 or image.dtype != np.uint8:
        raise ValueError("Expected an RGB uint8 image with shape (H, W, 3).")

    cfg = config if config is not None else PreprocessingConfig()

    denoised = cv2.bilateralFilter(
        image,
        d=cfg.bilateral_d,
        sigmaColor=cfg.sigma_color,
        sigmaSpace=cfg.sigma_space,
    )

    balanced = white_balance(denoised, cfg.wb_strength)
    corrected = gamma_correction(balanced, cfg.gamma)

    return clahe_enhancement(
        corrected,
        cfg.clahe_clip,
        cfg.clahe_grid,
    )
