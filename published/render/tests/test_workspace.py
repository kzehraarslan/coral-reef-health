"""Behavioral checks for UI-independent workspace image helpers."""

import cv2
import numpy as np
import pytest

from coral_reef import workspace
from coral_reef.preprocessing.pipeline import PreprocessingConfig


@pytest.fixture
def rgb_image() -> np.ndarray:
    y, x = np.indices((7, 11))
    return np.stack(
        [(17 * x + 3 * y) % 256, (5 * x + 19 * y + 37) % 256,
         (11 * x + 7 * y + 83) % 256],
        axis=-1,
    ).astype(np.uint8)


def test_workspace_constants_preserve_existing_limits_and_default() -> None:
    assert workspace.MAX_IMAGE_PIXELS == 12_000_000
    assert workspace.DEFAULT_WB_STRENGTH == PreprocessingConfig().wb_strength == 0.5


def test_dimensions_are_width_then_height(rgb_image: np.ndarray) -> None:
    original = rgb_image.copy()
    assert workspace.image_dimensions(rgb_image) == (11, 7)
    np.testing.assert_array_equal(rgb_image, original)


def test_png_round_trip_preserves_rgb_pixels_and_input(rgb_image: np.ndarray) -> None:
    original = rgb_image.copy()
    encoded = workspace.encode_png(rgb_image)
    assert isinstance(encoded, bytes)
    assert encoded.startswith(b"\x89PNG\r\n\x1a\n")

    decoded = cv2.imdecode(np.frombuffer(encoded, dtype=np.uint8), cv2.IMREAD_COLOR)
    assert decoded is not None
    restored = cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB)
    assert restored.shape == rgb_image.shape
    assert restored.dtype == np.uint8
    np.testing.assert_array_equal(restored, original)
    np.testing.assert_array_equal(rgb_image, original)


@pytest.mark.parametrize("operation", [workspace.image_dimensions, workspace.encode_png])
@pytest.mark.parametrize(
    ("image", "exception"),
    [(None, TypeError), (np.zeros((0, 2, 3), dtype=np.uint8), ValueError)],
    ids=["not-array", "empty-image"],
)
def test_helpers_reject_invalid_input_before_opencv(
    monkeypatch, operation, image: object, exception: type[Exception]
) -> None:
    def unexpected_call(*args, **kwargs):
        pytest.fail("Invalid image reached OpenCV.")

    monkeypatch.setattr(workspace.cv2, "cvtColor", unexpected_call)
    monkeypatch.setattr(workspace.cv2, "imencode", unexpected_call)
    with pytest.raises(exception):
        operation(image)


def test_png_encoder_false_result_is_reported(
    monkeypatch, rgb_image: np.ndarray
) -> None:
    monkeypatch.setattr(
        workspace.cv2, "imencode", lambda *args: (False, np.array([], dtype=np.uint8))
    )
    with pytest.raises(RuntimeError, match="PNG encoding failed"):
        workspace.encode_png(rgb_image)


def test_unexpected_png_encoder_error_propagates(
    monkeypatch, rgb_image: np.ndarray
) -> None:
    error = cv2.error("synthetic encoder failure")

    def fail(*args):
        raise error

    monkeypatch.setattr(workspace.cv2, "imencode", fail)
    with pytest.raises(cv2.error) as raised:
        workspace.encode_png(rgb_image)
    assert raised.value is error
