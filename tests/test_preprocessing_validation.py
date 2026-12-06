"""Boundary tests for the public RGB uint8 preprocessing contract."""

from decimal import Decimal
from fractions import Fraction

import numpy as np
import pytest

from coral_reef.preprocessing import pipeline
from coral_reef.preprocessing.pipeline import (
    PreprocessingConfig,
    clahe_enhancement,
    gamma_correction,
    preprocess_underwater,
    white_balance,
)


@pytest.fixture
def rgb_image() -> np.ndarray:
    return np.arange(8 * 10 * 3, dtype=np.uint8).reshape(8, 10, 3)


@pytest.mark.parametrize("image", [None, [], 7, True])
def test_pipeline_rejects_non_array_input(image: object) -> None:
    with pytest.raises(TypeError, match="Image"):
        preprocess_underwater(image)


@pytest.mark.parametrize(
    "image",
    [
        np.array(0, dtype=np.uint8),
        np.zeros((8,), dtype=np.uint8),
        np.zeros((8, 8), dtype=np.uint8),
        np.zeros((1, 8, 8, 3), dtype=np.uint8),
        np.zeros((8, 8, 1), dtype=np.uint8),
        np.zeros((8, 8, 4), dtype=np.uint8),
        np.zeros((8, 8, 3), dtype=np.float32),
        np.zeros((8, 8, 3), dtype=np.bool_),
        np.zeros((0, 8, 3), dtype=np.uint8),
        np.zeros((8, 0, 3), dtype=np.uint8),
    ],
    ids=[
        "scalar", "one-dimensional", "grayscale", "batch", "one-channel",
        "rgba", "float", "bool", "empty-height", "empty-width",
    ],
)
def test_pipeline_rejects_malformed_images(image: np.ndarray) -> None:
    with pytest.raises(ValueError):
        preprocess_underwater(image)


@pytest.mark.parametrize(
    "operation",
    [
        pytest.param(lambda image: white_balance(image, 0.5), id="white-balance"),
        pytest.param(lambda image: gamma_correction(image, 0.85), id="gamma"),
        pytest.param(
            lambda image: clahe_enhancement(image, 2.0, (8, 8)), id="clahe"
        ),
    ],
)
@pytest.mark.parametrize(
    ("image", "exception"),
    [
        (None, TypeError),
        (np.zeros((0, 8, 3), dtype=np.uint8), ValueError),
        (np.zeros((8, 0, 3), dtype=np.uint8), ValueError),
        (np.zeros((8, 8, 4), dtype=np.uint8), ValueError),
        (np.zeros((8, 8, 3), dtype=np.float32), ValueError),
    ],
    ids=["not-array", "empty-height", "empty-width", "rgba", "float"],
)
def test_public_helpers_validate_images_before_processing(
    operation, image: object, exception: type[Exception]
) -> None:
    with pytest.raises(exception):
        operation(image)


@pytest.mark.parametrize(
    "field", ["sigma_color", "sigma_space", "wb_strength", "gamma", "clahe_clip"]
)
@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_config_rejects_nonfinite_parameters(field: str, value: float) -> None:
    with pytest.raises(ValueError, match=field):
        PreprocessingConfig(**{field: value})


@pytest.mark.parametrize(
    "field", ["sigma_color", "sigma_space", "wb_strength", "gamma", "clahe_clip"]
)
@pytest.mark.parametrize("value", [True, np.bool_(False), "0.5", None, 1j])
def test_config_rejects_unsupported_real_types(field: str, value: object) -> None:
    with pytest.raises(TypeError, match=field):
        PreprocessingConfig(**{field: value})


@pytest.mark.parametrize("value", [Decimal("0.85"), Fraction(17, 20)])
def test_config_rejects_unsupported_numeric_objects(value: object) -> None:
    with pytest.raises(TypeError, match="gamma"):
        PreprocessingConfig(gamma=value)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("gamma", 0.0),
        ("gamma", -0.1),
        ("wb_strength", -0.1),
        ("wb_strength", 1.1),
        ("bilateral_d", -(2**31) - 1),
        ("bilateral_d", 2**31),
        ("clahe_grid", (0, 8)),
        ("clahe_grid", (8, -1)),
        ("clahe_grid", (2**31, 8)),
        ("clahe_grid", (8,)),
        ("clahe_grid", (8, 8, 8)),
    ],
)
def test_config_rejects_out_of_range_values(field: str, value: object) -> None:
    with pytest.raises(ValueError, match=f"(?i){field}"):
        PreprocessingConfig(**{field: value})


@pytest.mark.parametrize("value", [True, np.bool_(True), 9.0, "9", None])
def test_config_requires_integral_bilateral_diameter(value: object) -> None:
    with pytest.raises(TypeError, match="bilateral_d"):
        PreprocessingConfig(bilateral_d=value)


@pytest.mark.parametrize(
    "value", [[8, 8], None, "8,8", (8.0, 8), (8, True), (np.bool_(True), 8)]
)
def test_config_requires_an_integer_grid_tuple(value: object) -> None:
    with pytest.raises(TypeError, match="clahe_grid"):
        PreprocessingConfig(clahe_grid=value)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
@pytest.mark.parametrize("operation", ["gamma", "white-balance", "clahe"])
def test_helpers_reject_nonfinite_parameters(
    rgb_image: np.ndarray, operation: str, value: float
) -> None:
    with pytest.raises(ValueError):
        if operation == "gamma":
            gamma_correction(rgb_image, value)
        elif operation == "white-balance":
            white_balance(rgb_image, value)
        else:
            clahe_enhancement(rgb_image, value, (8, 8))


@pytest.mark.parametrize(
    "operation",
    [
        pytest.param(lambda image: gamma_correction(image, True), id="gamma-bool"),
        pytest.param(lambda image: gamma_correction(image, "0.85"), id="gamma-str"),
        pytest.param(lambda image: white_balance(image, False), id="wb-bool"),
        pytest.param(lambda image: white_balance(image, None), id="wb-none"),
        pytest.param(
            lambda image: clahe_enhancement(image, True, (8, 8)), id="clahe-bool"
        ),
        pytest.param(
            lambda image: clahe_enhancement(image, 2.0, (8.0, 8)), id="grid-float"
        ),
    ],
)
def test_helpers_reject_unsupported_parameter_types(
    rgb_image: np.ndarray, operation
) -> None:
    with pytest.raises(TypeError):
        operation(rgb_image)


@pytest.mark.parametrize("config", [{}, False, object()])
def test_pipeline_rejects_wrong_config_type(
    rgb_image: np.ndarray, config: object
) -> None:
    with pytest.raises(TypeError, match="config"):
        preprocess_underwater(rgb_image, config)


@pytest.mark.parametrize("diameter", [0, -1])
def test_existing_opencv_automatic_modes_remain_supported(
    rgb_image: np.ndarray, diameter: int
) -> None:
    config = PreprocessingConfig(
        bilateral_d=diameter, sigma_color=0.0, sigma_space=0.0, clahe_clip=0.0
    )
    output = preprocess_underwater(rgb_image, config)
    assert output.shape == rgb_image.shape
    assert output.dtype == np.uint8


@pytest.mark.parametrize("real_type", [np.float32, np.float64])
@pytest.mark.parametrize("integer_type", [np.int32, np.int64])
def test_numpy_scalar_configuration_remains_supported(
    rgb_image: np.ndarray, real_type, integer_type
) -> None:
    config = PreprocessingConfig(
        bilateral_d=integer_type(9),
        sigma_color=real_type(75),
        sigma_space=real_type(75),
        wb_strength=real_type(0.5),
        gamma=real_type(0.85),
        clahe_clip=real_type(2),
        clahe_grid=(integer_type(8), integer_type(8)),
    )
    output = preprocess_underwater(rgb_image, config)
    assert output.shape == rgb_image.shape
    assert output.dtype == np.uint8


@pytest.fixture
def _forbid_opencv(monkeypatch) -> None:
    def unexpected_call(*args, **kwargs):
        pytest.fail("Temporal parameters must be rejected before OpenCV is called.")

    for name in ("bilateralFilter", "cvtColor", "createCLAHE", "LUT"):
        monkeypatch.setattr(pipeline.cv2, name, unexpected_call)


@pytest.mark.parametrize(
    "temporal",
    [np.timedelta64(1, "ns"), np.datetime64("2026-12-06")],
    ids=["timedelta", "datetime"],
)
@pytest.mark.parametrize(
    ("field", "grid_index"),
    [
        ("bilateral_d", None),
        ("sigma_color", None),
        ("sigma_space", None),
        ("wb_strength", None),
        ("gamma", None),
        ("clahe_clip", None),
        ("clahe_grid", 0),
        ("clahe_grid", 1),
    ],
    ids=[
        "diameter", "sigma-color", "sigma-space", "white-balance", "gamma",
        "clip-limit", "grid-width", "grid-height",
    ],
)
def test_config_rejects_temporal_scalars_before_opencv(
    rgb_image: np.ndarray, _forbid_opencv, temporal, field: str, grid_index: int | None
) -> None:
    value = temporal
    if grid_index is not None:
        grid = [8, 8]
        grid[grid_index] = temporal
        value = tuple(grid)

    with pytest.raises(TypeError, match=field):
        preprocess_underwater(rgb_image, PreprocessingConfig(**{field: value}))


@pytest.mark.parametrize(
    "temporal",
    [np.timedelta64(1, "ns"), np.datetime64("2026-12-06")],
    ids=["timedelta", "datetime"],
)
@pytest.mark.parametrize(
    ("operation", "parameter"),
    [
        pytest.param(
            lambda image, value: white_balance(image, value),
            "strength",
            id="white-balance",
        ),
        pytest.param(
            lambda image, value: gamma_correction(image, value),
            "gamma",
            id="gamma",
        ),
        pytest.param(
            lambda image, value: clahe_enhancement(image, value, (8, 8)),
            "clahe_clip",
            id="clip-limit",
        ),
        pytest.param(
            lambda image, value: clahe_enhancement(image, 2.0, (value, 8)),
            "clahe_grid",
            id="grid-width",
        ),
        pytest.param(
            lambda image, value: clahe_enhancement(image, 2.0, (8, value)),
            "clahe_grid",
            id="grid-height",
        ),
    ],
)
def test_public_helpers_reject_temporal_scalars_before_opencv(
    rgb_image: np.ndarray, _forbid_opencv, operation, parameter: str, temporal
) -> None:
    with pytest.raises(TypeError, match=parameter):
        operation(rgb_image, temporal)
