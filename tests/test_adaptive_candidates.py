"""Regression and contract checks for the isolated adaptive candidates."""

import numpy as np
import pytest

from coral_reef.preprocessing import adaptive, pipeline


@pytest.mark.parametrize("shape", [(1, 1), (9, 11), (128, 129), (257, 513), (513, 257)])
def test_candidates_against_reference(shape):
    raw = np.random.default_rng(17).integers(0, 256, (*shape, 3), dtype=np.uint8)
    before = raw.copy()
    a05 = pipeline.clahe_enhancement(pipeline.white_balance(raw, .5), 2., (8, 8))
    matrix = np.asarray(adaptive.M2_MATRIX, dtype=np.float64)
    color = np.rint(np.clip(raw.astype(np.float64) / 255. @ matrix, 0, 1) * 255)
    m2c = pipeline.clahe_enhancement(color.astype(np.uint8), 2., (8, 8))
    assert np.array_equal(adaptive.enhance_a05(raw), a05)
    assert np.array_equal(adaptive.enhance_m2c(raw), m2c)
    assert np.array_equal(raw, before)


@pytest.mark.parametrize("shape", [(1, 1), (12, 15), (260, 533), (533, 260)])
def test_feature_schema_and_determinism(shape):
    raw = np.random.default_rng(19).integers(0, 256, (*shape, 3), dtype=np.uint8)
    before = raw.copy()
    features = adaptive.extract_features(raw)
    assert len(adaptive.FEATURE_NAMES) == 18
    assert features.shape == (18,)
    assert features.dtype == np.float64
    assert np.isfinite(features).all()
    assert np.array_equal(features, adaptive.extract_features(raw.copy()))
    assert np.array_equal(raw, before)


@pytest.mark.parametrize("color,fraction_index", [(0, 15), (255, 16)])
def test_constant_gray_features(color, fraction_index):
    raw = np.full((14, 17, 3), color, dtype=np.uint8)
    features = adaptive.extract_features(raw)
    assert np.allclose(features[0:3], color / 255)
    assert np.allclose(features[3:8], 0.)
    assert np.allclose(features[13:15], 0.)
    assert features[fraction_index] == 1
    assert features[-1] == 0


@pytest.mark.parametrize("function", [
    adaptive.enhance_a05, adaptive.enhance_m2c, adaptive.extract_features,
])
@pytest.mark.parametrize("bad", [
    np.zeros((0, 4, 3), dtype=np.uint8),
    np.zeros((5, 5), dtype=np.uint8),
    np.zeros((5, 5, 3), dtype=np.float32),
])
def test_invalid_image(function, bad):
    with pytest.raises(ValueError):
        function(bad)


def test_noncontiguous_image():
    raw = np.random.default_rng(29).integers(0, 256, (64, 64, 3), dtype=np.uint8)
    sliced = raw[::2, ::2]
    for function in (adaptive.enhance_a05, adaptive.enhance_m2c, adaptive.extract_features):
        assert np.array_equal(function(sliced), function(np.ascontiguousarray(sliced)))


def test_frozen_feature_order_and_matrix():
    assert adaptive.FEATURE_NAMES == (
        "r_mean", "g_mean", "b_mean", "r_std", "g_std", "b_std",
        "r_minus_g", "r_minus_b", "gray_mean", "gray_std", "gray_p10",
        "gray_p50", "gray_p90", "grad_mean", "grad_std", "dark_fraction",
        "bright_fraction", "sat_mean",
    )
    assert np.asarray(adaptive.M2_MATRIX).shape == (3, 3)
