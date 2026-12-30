"""Selector tests use synthetic trees; the fitted model is not public."""

import hashlib
import json

import numpy as np
import pytest

from coral_reef.preprocessing import adaptive
from coral_reef.preprocessing import adaptive_selector as module


@pytest.fixture
def leaf_model(monkeypatch, tmp_path):
    def create(delta, *, mutate=None):
        leaf = {"left": [-1], "right": [-1], "feature": [-2],
                "threshold": [-2.0], "value": [delta]}
        data = {
            "format": module.MODEL_FORMAT,
            "feature_names": list(adaptive.FEATURE_NAMES),
            "training_table_sha256": module.TRAINING_SHA256,
            "model_record_sha256": module.MODEL_RECORD_SHA256,
            "target": "SSIM(M2C)-SSIM(A05)",
            "choice": "positive -> M2C, otherwise A05",
            "rf_parameters": {"n_estimators": 200, "min_samples_leaf": 8,
                              "max_features": .8, "random_state": 20261222, "n_jobs": 1},
            "matrices": {"M2": [list(row) for row in adaptive.M2_MATRIX]},
            "trees": [dict(leaf) for _ in range(module.TREE_COUNT)],
        }
        if mutate:
            mutate(data)
        raw = json.dumps(data).encode()
        monkeypatch.setattr(module, "MODEL_SIZE", len(raw))
        monkeypatch.setattr(module, "MODEL_SHA256", hashlib.sha256(raw).hexdigest())
        path = tmp_path / "fixture.json"
        path.write_bytes(raw)
        return path
    return create


@pytest.mark.parametrize("delta,method", [(0.25, "M2C"), (0., "A05"), (-.25, "A05")])
def test_full_selection(leaf_model, delta, method):
    selector = module.load_frozen_selector(leaf_model(delta))
    raw = np.random.default_rng(42).integers(0, 256, (17, 19, 3), dtype=np.uint8)
    before = raw.copy()
    result = module.enhance_adaptive(raw, selector)
    expected = adaptive.enhance_m2c(raw) if method == "M2C" else adaptive.enhance_a05(raw)
    assert result.method == method
    assert result.predicted_delta == delta
    assert np.array_equal(result.image, expected)
    assert np.array_equal(raw, before)


def test_float32_threshold_semantics_and_tree_traversal(leaf_model):
    def mutate(data):
        data["trees"] = [{
            "left": [1, -1, -1], "right": [2, -1, -1],
            "feature": [0, -2, -2], "threshold": [.5, -2., -2.],
            "value": [0., -.25, .25],
        } for _ in range(module.TREE_COUNT)]
    selector = module.load_frozen_selector(leaf_model(.0, mutate=mutate))
    features = np.zeros(18)
    features[0] = .5 + 1e-10
    assert selector.predict_delta(features) == -.25  # rounds to .5 in float32
    features[0] = .51
    assert selector.predict_delta(features) == .25


@pytest.mark.parametrize("bad", [np.ones(17), np.full(18, np.nan),
                                np.full(18, np.inf), np.full(18, 1e100),
                                np.ones(18, dtype=bool), np.full(18, "x")])
def test_bad_features(leaf_model, bad):
    selector = module.load_frozen_selector(leaf_model(.0))
    with pytest.raises(ValueError):
        selector.predict_delta(bad)


def test_tampered_and_oversized_artifacts(leaf_model):
    path = leaf_model(.25)
    raw = path.read_bytes()
    path.write_bytes(raw[:-1] + b" ")
    with pytest.raises(ValueError, match="integrity"):
        module.load_frozen_selector(path)
    path.write_bytes(raw + b"x")
    with pytest.raises(ValueError, match="integrity"):
        module.load_frozen_selector(path)


@pytest.mark.parametrize("change", [
    lambda d: d.update(feature_names=["wrong"]),
    lambda d: d.update(trees=[]),
    lambda d: d.update(training_table_sha256="wrong"),
    lambda d: d["trees"][0].update(left=[0], right=[0], feature=[0]),
    lambda d: d["trees"][0].update(value=[float("nan")]),
])
def test_invalid_schema_even_with_matching_hash(leaf_model, change):
    path = leaf_model(.25, mutate=change)
    with pytest.raises(ValueError):
        module.load_frozen_selector(path)


def test_missing_artifact_is_explicit(tmp_path):
    with pytest.raises(FileNotFoundError):
        module.load_frozen_selector(tmp_path / "missing.json")


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_nonfinite_decision(value):
    with pytest.raises(ValueError):
        module.select_method(value)
