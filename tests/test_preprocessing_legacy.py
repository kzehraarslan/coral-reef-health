"""Regression against the repository's pre-validation direct-gamma v1 pipeline.

Reference: Task 06 baseline, gamma exponent 0.85 and partial Gray World strength 0.5.
This reference does not represent the historical inverse-gamma notebook.
"""

import cv2
import numpy as np
import pytest

from coral_reef.preprocessing.pipeline import preprocess_underwater


def legacy_bhd_preprocessing(image: np.ndarray) -> np.ndarray:
    """Frozen repository direct-gamma v1 reference (exponent 0.85)."""
    denoised = cv2.bilateralFilter(image, d=9, sigmaColor=75, sigmaSpace=75)

    result = denoised.copy().astype(np.float32)
    avg_all = np.mean(result)

    for i in range(3):
        avg_ch = np.mean(result[:, :, i])
        correction = avg_all / (avg_ch + 1e-6)
        result[:, :, i] = result[:, :, i] * (1 + 0.5 * (correction - 1))

    balanced = np.clip(result, 0, 255).astype(np.uint8)

    table = np.array([((i / 255.0) ** 0.85) * 255 for i in range(256)]).astype(np.uint8)

    corrected = cv2.LUT(balanced, table)

    lab = cv2.cvtColor(corrected, cv2.COLOR_RGB2LAB)
    l, a, b = cv2.split(lab)

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

    enhanced = cv2.merge([clahe.apply(l), a, b])
    return cv2.cvtColor(enhanced, cv2.COLOR_LAB2RGB)


@pytest.mark.parametrize("seed", [7, 42, 2026])
def test_pipeline_matches_original_bhd(seed: int) -> None:
    rng = np.random.default_rng(seed)
    image = rng.integers(0, 256, size=(64, 64, 3), dtype=np.uint8)

    expected = legacy_bhd_preprocessing(image)
    actual = preprocess_underwater(image)

    np.testing.assert_array_equal(actual, expected)


def test_pipeline_matches_original_on_gray_image() -> None:
    image = np.full((32, 32, 3), 120, dtype=np.uint8)

    np.testing.assert_array_equal(
        preprocess_underwater(image),
        legacy_bhd_preprocessing(image),
    )
