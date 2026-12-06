"""Callback contract tests without starting a web server."""

import importlib.util
import tempfile
from pathlib import Path

import cv2
import numpy as np
import pytest

from coral_reef.preprocessing.pipeline import preprocess_underwater


@pytest.fixture(scope="module")
def app():
    if importlib.util.find_spec("gradio") is None:
        pytest.skip("Demo tests require Gradio; full validation needs .[dev,demo].")
    root = Path(__file__).resolve().parents[1]
    with (
        tempfile.TemporaryDirectory(prefix="coral-demo-tests-") as scratch,
        pytest.MonkeyPatch.context() as patch,
    ):
        patch.setenv("GRADIO_ANALYTICS_ENABLED", "False")
        patch.setenv("HF_HUB_OFFLINE", "1")
        patch.setenv("HF_HUB_DISABLE_TELEMETRY", "1")
        patch.setenv("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")
        patch.setenv("GRADIO_TEMP_DIR", scratch)
        spec = importlib.util.spec_from_file_location(
            "aquaenhance_callback_tests", root / "apps/demo/app.py"
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        try:
            yield module
        finally:
            module.demo.close()


@pytest.fixture
def rgb_image() -> np.ndarray:
    return np.arange(8 * 10 * 3, dtype=np.uint8).reshape(8, 10, 3)


def test_callback_preserves_valid_output_and_input(app, rgb_image: np.ndarray) -> None:
    original = rgb_image.copy()
    output = app.enhance(rgb_image, 0.5)
    np.testing.assert_array_equal(output, preprocess_underwater(original))
    np.testing.assert_array_equal(rgb_image, original)
    assert output.dtype == np.uint8
    assert output.shape == original.shape


def test_callback_uses_nondefault_white_balance(app, monkeypatch) -> None:
    fixtures = Path(__file__).parent / "fixtures"
    images = {}
    for name in (
        "synthetic_rgb.png",
        "synthetic_direct_gamma_wb025.png",
        "synthetic_direct_gamma_default.png",
    ):
        bgr = cv2.imread(str(fixtures / name), cv2.IMREAD_COLOR)
        assert bgr is not None, f"Missing or unreadable regression fixture: {name}"
        images[name] = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    image = images["synthetic_rgb.png"]
    original = image.copy()
    expected = images["synthetic_direct_gamma_wb025.png"]
    default = images["synthetic_direct_gamma_default.png"]
    received_strengths = []

    def processing(received_image, config):
        received_strengths.append(config.wb_strength)
        return preprocess_underwater(received_image, config)

    monkeypatch.setattr(app, "preprocess_underwater", processing)
    output = app.enhance(image, 0.25)

    assert received_strengths == [0.25]
    np.testing.assert_array_equal(output, expected)
    assert not np.array_equal(expected, default)
    np.testing.assert_array_equal(image, original)


def test_callback_reports_missing_image(app) -> None:
    with pytest.raises(app.gr.Error, match="Lütfen önce bir görüntü yükleyin"):
        app.enhance(None, 0.5)


@pytest.mark.parametrize(
    "image",
    [
        [],
        7,
        np.array(0, dtype=np.uint8),
        np.zeros((8,), dtype=np.uint8),
        np.zeros((8, 8), dtype=np.uint8),
        np.zeros((1, 8, 8, 3), dtype=np.uint8),
        np.zeros((8, 8, 1), dtype=np.uint8),
        np.zeros((8, 8, 4), dtype=np.uint8),
        np.zeros((8, 8, 3), dtype=np.float32),
        np.zeros((0, 8, 3), dtype=np.uint8),
        np.zeros((8, 0, 3), dtype=np.uint8),
    ],
    ids=[
        "list", "integer", "scalar", "one-dimensional", "grayscale", "batch",
        "one-channel", "rgba", "float", "empty-height", "empty-width",
    ],
)
def test_callback_reports_invalid_images(app, image: object) -> None:
    with pytest.raises(app.gr.Error, match="Geçersiz görüntü"):
        app.enhance(image, 0.5)


@pytest.mark.parametrize(
    "strength",
    [-0.1, 1.1, float("nan"), float("inf"), float("-inf"), True, "0.5", None],
)
def test_callback_reports_invalid_parameters(
    app, rgb_image: np.ndarray, strength: object
) -> None:
    with pytest.raises(app.gr.Error, match="Geçersiz ön işleme parametresi"):
        app.enhance(rgb_image, strength)


def test_callback_accepts_exactly_twelve_megapixels(app, monkeypatch) -> None:
    image = np.broadcast_to(np.zeros((1, 1, 3), dtype=np.uint8), (3000, 4000, 3))
    sentinel = np.zeros((1, 1, 3), dtype=np.uint8)
    calls = []

    def processing(received_image, config):
        calls.append((received_image, config))
        return sentinel

    monkeypatch.setattr(app, "preprocess_underwater", processing)
    assert app.enhance(image, 0.5) is sentinel
    assert len(calls) == 1
    assert calls[0][0] is image
    assert calls[0][1].wb_strength == 0.5


def test_callback_rejects_over_twelve_megapixels_before_processing(
    app, monkeypatch
) -> None:
    image = np.broadcast_to(np.zeros((1, 1, 3), dtype=np.uint8), (3001, 4000, 3))

    def processing(*args):
        pytest.fail("An oversized image must not reach preprocessing.")

    monkeypatch.setattr(app, "preprocess_underwater", processing)
    with pytest.raises(app.gr.Error, match="12 megapiksel"):
        app.enhance(image, 0.5)


@pytest.mark.parametrize(
    "error",
    [
        ValueError("synthetic internal value error"),
        RuntimeError("synthetic internal runtime error"),
        cv2.error("synthetic internal OpenCV error"),
    ],
    ids=["value-error", "runtime-error", "opencv-error"],
)
def test_callback_does_not_suppress_internal_failures(
    app, monkeypatch, rgb_image: np.ndarray, error: Exception
) -> None:
    def processing(*args):
        raise error

    monkeypatch.setattr(app, "preprocess_underwater", processing)
    with pytest.raises(type(error)) as raised:
        app.enhance(rgb_image, 0.5)
    assert raised.value is error
