"""Unit tests for the underwater image preprocessing pipeline."""

import numpy as np
import pytest

from coral_reef.preprocessing.pipeline import (
    gamma_correction,
    preprocess_underwater,
    white_balance,
)


def test_gamma_one_preserves_image() -> None:
    image = np.array([[[0, 64, 128], [192, 240, 255]]], dtype=np.uint8)

    result = gamma_correction(image, gamma=1.0)

    np.testing.assert_array_equal(result, image)


def test_gamma_below_one_brightens_midtones() -> None:
    image = np.full((8, 8, 3), 64, dtype=np.uint8)

    result = gamma_correction(image, gamma=0.85)

    assert np.all(result > image)


def test_white_balance_preserves_neutral_gray() -> None:
    image = np.full((8, 8, 3), 120, dtype=np.uint8)

    result = white_balance(image, strength=0.5)

    np.testing.assert_array_equal(result, image)


def test_pipeline_preserves_shape_dtype_and_input() -> None:
    image = np.arange(16 * 16 * 3, dtype=np.uint8).reshape(16, 16, 3)
    original = image.copy()

    result = preprocess_underwater(image)

    assert result.shape == image.shape
    assert result.dtype == np.uint8
    np.testing.assert_array_equal(image, original)


@pytest.mark.parametrize(
    "image",
    [
        np.zeros((16, 16), dtype=np.uint8),
        np.zeros((16, 16, 3), dtype=np.float32),
    ],
)
def test_pipeline_rejects_invalid_images(image: np.ndarray) -> None:
    with pytest.raises(ValueError):
        preprocess_underwater(image)


def test_gamma_rejects_nonpositive_values() -> None:
    image = np.zeros((8, 8, 3), dtype=np.uint8)

    with pytest.raises(ValueError):
        gamma_correction(image, gamma=0)
