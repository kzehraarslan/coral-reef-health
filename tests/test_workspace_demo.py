"""Workspace state and PNG export behavior without starting a server."""

import importlib.util
import re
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
        tempfile.TemporaryDirectory(prefix="aqua-workspace-tests-") as scratch,
        pytest.MonkeyPatch.context() as patch,
    ):
        patch.setenv("GRADIO_ANALYTICS_ENABLED", "False")
        patch.setenv("HF_HUB_OFFLINE", "1")
        patch.setenv("HF_HUB_DISABLE_TELEMETRY", "1")
        patch.setenv("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")
        patch.setenv("GRADIO_TEMP_DIR", scratch)
        spec = importlib.util.spec_from_file_location(
            "aquaenhance_workspace_tests", root / "apps/demo/app.py"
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


def assert_state(app, updates: dict, state: str) -> None:
    assert re.search(rf"data-state=['\"]{state}['\"]", updates[app.workspace_status])


def assert_result_cleared(app, updates: dict) -> None:
    assert updates[app.result_image] is None
    assert updates[app.export_button]["value"] is None
    assert updates[app.export_button]["interactive"] is False


def test_upload_sets_actual_image_dimensions_and_ready_state(
    app, rgb_image: np.ndarray
) -> None:
    original = rgb_image.copy()
    updates = app.prepare_image(rgb_image)

    assert_state(app, updates, "ready")
    assert updates[app.source_image] is rgb_image
    assert updates[app.image_state] is rgb_image
    assert re.search(r"10\s*[×x]\s*8", updates[app.source_info])
    assert updates[app.process_button]["interactive"] is True
    assert_result_cleared(app, updates)
    np.testing.assert_array_equal(rgb_image, original)


def test_empty_upload_disables_processing_and_clears_result(app) -> None:
    updates = app.prepare_image(None)

    assert_state(app, updates, "empty")
    assert updates[app.source_image] is None
    assert updates[app.image_state] is None
    assert updates[app.process_button]["interactive"] is False
    assert_result_cleared(app, updates)


@pytest.mark.parametrize(
    "image, message",
    [
        (np.zeros((8, 10), dtype=np.uint8), "Geçersiz görüntü"),
        (
            np.broadcast_to(
                np.zeros((1, 1, 3), dtype=np.uint8), (3001, 4000, 3)
            ),
            "12 megapiksel",
        ),
    ],
    ids=["invalid-rgb-shape", "over-twelve-megapixels"],
)
def test_invalid_upload_has_actionable_error_without_processing(
    app, monkeypatch, image: np.ndarray, message: str
) -> None:
    def processing(*args):
        pytest.fail("Upload validation must not run the enhancement pipeline.")

    monkeypatch.setattr(app, "preprocess_underwater", processing)
    updates = app.prepare_image(image)

    assert_state(app, updates, "error")
    assert message in updates[app.workspace_status]
    assert updates[app.source_image] is None
    assert updates[app.image_state] is None
    assert updates[app.process_button]["interactive"] is False
    assert_result_cleared(app, updates)


@pytest.mark.parametrize("has_image", [True, False], ids=["loaded", "empty"])
def test_parameter_change_invalidates_previous_output_only(
    app, rgb_image: np.ndarray, has_image: bool
) -> None:
    image = rgb_image if has_image else None
    updates = app.invalidate_result(image)

    assert_state(app, updates, "ready" if has_image else "empty")
    assert_result_cleared(app, updates)
    assert "value" not in updates.get(app.source_image, {})
    assert app.image_state not in updates


@pytest.mark.parametrize("has_image", [True, False], ids=["loaded", "empty"])
def test_reset_restores_default_and_retains_loaded_image(
    app, rgb_image: np.ndarray, has_image: bool
) -> None:
    image = rgb_image if has_image else None
    original = rgb_image.copy()
    updates = app.reset_parameters(image)

    assert updates[app.wb_control]["value"] == 0.5
    assert_state(app, updates, "ready" if has_image else "empty")
    assert_result_cleared(app, updates)
    assert "value" not in updates.get(app.source_image, {})
    assert app.image_state not in updates
    np.testing.assert_array_equal(rgb_image, original)


def test_processing_reports_real_result_and_lossless_png_export(
    app, monkeypatch, tmp_path: Path
) -> None:
    fixtures = Path(__file__).parent / "fixtures"
    source_bgr = cv2.imread(str(fixtures / "synthetic_rgb.png"), cv2.IMREAD_COLOR)
    expected_bgr = cv2.imread(
        str(fixtures / "synthetic_direct_gamma_wb025.png"), cv2.IMREAD_COLOR
    )
    assert source_bgr is not None and expected_bgr is not None
    image = cv2.cvtColor(source_bgr, cv2.COLOR_BGR2RGB)
    expected = cv2.cvtColor(expected_bgr, cv2.COLOR_BGR2RGB)
    original = image.copy()
    strengths = []

    def processing(received_image, config):
        strengths.append(config.wb_strength)
        return preprocess_underwater(received_image, config)

    monkeypatch.setattr(app, "preprocess_underwater", processing)
    monkeypatch.setattr(app.demo, "GRADIO_CACHE", str(tmp_path))
    events = app.run_processing(image, 0.25)
    processing_updates = next(events)

    assert_state(app, processing_updates, "processing")
    assert strengths == []
    assert processing_updates[app.process_button]["interactive"] is False
    assert processing_updates[app.wb_control]["interactive"] is False
    assert_result_cleared(app, processing_updates)

    success = next(events)
    with pytest.raises(StopIteration):
        next(events)

    assert_state(app, success, "success")
    assert strengths == [0.25]
    np.testing.assert_array_equal(success[app.result_image], expected)
    np.testing.assert_array_equal(image, original)
    assert re.search(r"32\s*[×x]\s*24", success[app.result_info])
    assert "0.25" in success[app.result_info].replace(",", ".")
    assert success[app.process_button]["interactive"] is True
    assert success[app.wb_control]["interactive"] is True
    assert success[app.export_button]["interactive"] is True
    export_path = Path(success[app.export_button]["value"])
    assert export_path.is_file()
    assert export_path.resolve().is_relative_to(tmp_path.resolve())
    assert export_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    exported_bgr = cv2.imread(str(export_path), cv2.IMREAD_COLOR)
    assert exported_bgr is not None
    np.testing.assert_array_equal(
        cv2.cvtColor(exported_bgr, cv2.COLOR_BGR2RGB), expected
    )


@pytest.mark.parametrize(
    "image, strength, message",
    [
        (None, 0.5, "Lütfen önce bir görüntü yükleyin"),
        (np.zeros((8, 10), dtype=np.uint8), 0.5, "Geçersiz görüntü"),
        (
            np.zeros((8, 10, 3), dtype=np.uint8),
            float("nan"),
            "Geçersiz ön işleme parametresi",
        ),
    ],
    ids=["missing-image", "invalid-image", "invalid-parameter"],
)
def test_processing_expected_errors_clear_stale_output(
    app, image: object, strength: object, message: str
) -> None:
    events = list(app.run_processing(image, strength))
    error = events[-1]

    assert_state(app, error, "error")
    assert message in error[app.workspace_status]
    assert_result_cleared(app, error)
    assert error[app.wb_control]["interactive"] is True


def test_processing_internal_failure_propagates_and_failure_handler_unlocks(
    app, monkeypatch, rgb_image: np.ndarray
) -> None:
    error = RuntimeError("synthetic internal workspace failure")

    def processing(*args):
        raise error

    monkeypatch.setattr(app, "preprocess_underwater", processing)
    events = app.run_processing(rgb_image, 0.5)
    assert_state(app, next(events), "processing")
    with pytest.raises(RuntimeError) as raised:
        next(events)
    assert raised.value is error

    failure = app.on_processing_failure(rgb_image)
    assert_state(app, failure, "error")
    assert_result_cleared(app, failure)
    assert failure[app.process_button]["interactive"] is True
    assert failure[app.wb_control]["interactive"] is True
    assert failure[app.reset_button]["interactive"] is True
    assert failure[app.source_image]["interactive"] is True


def test_launch_options_expose_only_the_required_local_background(app) -> None:
    from urllib.parse import quote

    asset = (
        Path(__file__).resolve().parents[1]
        / "apps/demo/assets/ocean-environment-v1.webp"
    ).resolve()
    options = app.launch_options()

    assert asset.is_file()
    assert options["server_name"] == "127.0.0.1"
    assert options["share"] is False
    assert options["allowed_paths"] == [str(asset)]
    assert f'/gradio_api/file={quote(str(asset))}' in options["css"]
    assert "OCEAN_ASSET_PATH" not in options["css"]


def test_launch_options_fail_explicitly_when_local_background_is_missing(
    app, monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(app, "__file__", str(tmp_path / "app.py"))
    missing_asset = tmp_path / "assets" / "ocean-environment-v1.webp"

    with pytest.raises(
        FileNotFoundError, match="Required local ocean background is missing"
    ) as raised:
        app.launch_options()

    assert str(missing_asset) in str(raised.value)
