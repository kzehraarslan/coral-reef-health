"""Frozen UIEB A05/M2C candidates and raw-image features for V2.

Port of notebook 09_UIEB_Final_Test, without retraining or adjustable
parameters. V1 remains independent. The fitted selector is not bundled.
"""

import cv2
import numpy as np

from .pipeline import (
    PreprocessingConfig,
    clahe_enhancement,
    validate_rgb_image,
    white_balance,
)

FEATURE_NAMES = (
    "r_mean", "g_mean", "b_mean", "r_std", "g_std", "b_std",
    "r_minus_g", "r_minus_b", "gray_mean", "gray_std",
    "gray_p10", "gray_p50", "gray_p90", "grad_mean", "grad_std",
    "dark_fraction", "bright_fraction", "sat_mean",
)

# Frozen coefficients from research/evidence/uieb_adaptive/adaptive_models.json.
# Row RGB @ M2 on normalized sRGB code values (not linear RGB).
M2_MATRIX = (
    (0.4674854795434914, 0.03308051182394482, 0.002277571416924851),
    (0.7558201183734594, 0.8683277153676304, 0.1515199921479869),
    (-0.23434252372838446, 0.07719282926981656, 0.8281849961447794),
)
_CONFIG = PreprocessingConfig()


def enhance_a05(image: np.ndarray) -> np.ndarray:
    """A05 (mask 5): partial Gray World followed by LAB-L CLAHE."""
    validate_rgb_image(image)
    balanced = white_balance(image, _CONFIG.wb_strength)
    return clahe_enhancement(balanced, _CONFIG.clahe_clip, _CONFIG.clahe_grid)


def enhance_m2c(image: np.ndarray) -> np.ndarray:
    """M2 color correction matrix + CLAHE, in frozen research order."""
    validate_rgb_image(image)
    matrix = np.asarray(M2_MATRIX, dtype=np.float64)
    corrected = np.empty_like(image)
    for start in range(0, image.shape[0], 128):
        q = image[start:start + 128].astype(np.float64) / 255.0 @ matrix
        corrected[start:start + 128] = np.rint(
            np.clip(q, 0, 1) * 255
        ).astype(np.uint8)
    return clahe_enhancement(corrected, _CONFIG.clahe_clip, _CONFIG.clahe_grid)


def extract_features(raw: np.ndarray) -> np.ndarray:
    """Return the 18 frozen, ordered float64 features of the raw RGB image."""
    validate_rgb_image(raw)
    h, w = raw.shape[:2]
    scale = min(1.0, 256 / max(h, w))
    small = (
        cv2.resize(
            raw,
            (max(1, round(w * scale)), max(1, round(h * scale))),
            interpolation=cv2.INTER_AREA,
        )
        if scale < 1 else raw
    )
    a = small.astype(np.float64) / 255.0
    mu = a.mean(axis=(0, 1))
    sd = a.std(axis=(0, 1))
    gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3, scale=1/8,
                   borderType=cv2.BORDER_REFLECT_101)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3, scale=1/8,
                   borderType=cv2.BORDER_REFLECT_101)
    grad = cv2.magnitude(gx, gy)
    sat = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)[:, :, 1].mean() / 255.0
    result = np.array([
        *mu, *sd, mu[0] - mu[1], mu[0] - mu[2],
        gray.mean(), gray.std(), *np.quantile(gray, [.1, .5, .9]),
        grad.mean(), grad.std(), (gray <= .05).mean(),
        (gray >= .95).mean(), sat,
    ], dtype=np.float64)
    if result.shape != (len(FEATURE_NAMES),) or not np.isfinite(result).all():
        raise ValueError("Invalid adaptive feature vector.")
    return result
