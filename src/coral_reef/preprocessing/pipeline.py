"""Classical underwater image enhancement with an RGB uint8 input contract.

Public functions raise TypeError for unsupported object/parameter types and
ValueError for invalid image shapes, dtypes, or parameter values.
"""

from dataclasses import dataclass
from math import isfinite
from numbers import Integral

import cv2
import numpy as np


def validate_rgb_image(image: np.ndarray) -> None:
    """Require a non-empty (H, W, 3) RGB uint8 array without modifying it."""
    if not isinstance(image, np.ndarray):
        raise TypeError("Image must be a NumPy array.")
    if image.ndim != 3 or image.shape[2] != 3 or image.dtype != np.uint8:
        raise ValueError("Expected an RGB uint8 image with shape (H, W, 3).")
    if image.shape[0] == 0 or image.shape[1] == 0:
        raise ValueError("Image height and width must be positive.")


def _validate_finite_real(value: object, name: str) -> None:
    if isinstance(value, (bool, np.bool_, np.datetime64, np.timedelta64)) or (
        not isinstance(value, (int, float, np.integer, np.floating))
    ):
        raise TypeError(f"{name} must be a Python or NumPy real scalar.")
    try:
        finite = isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        raise ValueError(f"{name} must be finite.")


def _validate_integer(value: object, name: str, minimum: int) -> None:
    if isinstance(value, (bool, np.bool_, np.datetime64, np.timedelta64)) or (
        not isinstance(value, Integral)
    ):
        raise TypeError(f"{name} must be an integer.")
    if not minimum <= value <= 2**31 - 1:
        raise ValueError(f"{name} must be between {minimum} and {2**31 - 1}.")


def _validate_strength(strength: float, name: str = "strength") -> None:
    _validate_finite_real(strength, name)
    if not 0 <= strength <= 1:
        raise ValueError(f"{name} must be between 0 and 1.")


def _validate_gamma(gamma: float) -> None:
    _validate_finite_real(gamma, "gamma")
    if gamma <= 0:
        raise ValueError("Gamma must be positive.")


def _validate_clahe(clip_limit: float, grid_size: tuple[int, int]) -> None:
    _validate_finite_real(clip_limit, "clahe_clip")
    if not isinstance(grid_size, tuple):
        raise TypeError("clahe_grid must be a tuple of two positive integers.")
    if len(grid_size) != 2:
        raise ValueError("clahe_grid must contain exactly two integers.")
    for index, value in enumerate(grid_size):
        _validate_integer(value, f"clahe_grid[{index}]", minimum=1)


@dataclass(frozen=True)
class PreprocessingConfig:
    """Parameters for the repository's direct-gamma preprocessing version.

    Real parameters accept finite Python/NumPy int or float scalars, excluding
    bools and NumPy temporal scalars.
    WB strength is in [0, 1]; gamma is positive; the grid is a positive int32
    pair. Diameter is signed int32, retaining OpenCV's d <= 0 automatic mode.
    Nonpositive sigmas and clip limits retain OpenCV's existing fallback and
    no-clipping behavior. Validation never clamps or coerces parameter values.
    """

    bilateral_d: int = 9
    sigma_color: float = 75.0
    sigma_space: float = 75.0
    wb_strength: float = 0.5
    gamma: float = 0.85
    clahe_clip: float = 2.0
    clahe_grid: tuple[int, int] = (8, 8)

    def __post_init__(self) -> None:
        _validate_integer(self.bilateral_d, "bilateral_d", minimum=-(2**31))
        _validate_finite_real(self.sigma_color, "sigma_color")
        _validate_finite_real(self.sigma_space, "sigma_space")
        _validate_strength(self.wb_strength, "wb_strength")
        _validate_gamma(self.gamma)
        _validate_clahe(self.clahe_clip, self.clahe_grid)


def white_balance(image: np.ndarray, strength: float) -> np.ndarray:
    """Apply partial Gray World color balancing with strength in [0, 1]."""
    validate_rgb_image(image)
    _validate_strength(strength)
    result = image.copy().astype(np.float32)
    channel_mean = np.mean(result)

    for channel in range(3):
        mean = np.mean(result[:, :, channel])
        correction = channel_mean / (mean + 1e-6)
        result[:, :, channel] *= 1 + strength * (correction - 1)

    return np.clip(result, 0, 255).astype(np.uint8)


def gamma_correction(image: np.ndarray, gamma: float) -> np.ndarray:
    """Apply a finite positive gamma exponent through the existing LUT."""
    validate_rgb_image(image)
    _validate_gamma(gamma)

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
    """Apply CLAHE to LAB luminance; nonpositive clipping remains supported."""
    validate_rgb_image(image)
    _validate_clahe(clip_limit, grid_size)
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
    """Enhance RGB uint8 input with a validated config; leave input unchanged."""
    validate_rgb_image(image)
    if config is not None and not isinstance(config, PreprocessingConfig):
        raise TypeError("config must be a PreprocessingConfig or None.")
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
