"""Frozen, integrity-pinned random-forest inference for adaptive V2.

Use only the privately recovered JSON artifact. No pickle, joblib, fitting,
network access, fallback model, or request-controlled artifact path.
"""

import json
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite
from pathlib import Path

import numpy as np

from .adaptive import (
    FEATURE_NAMES,
    M2_MATRIX,
    enhance_a05,
    enhance_m2c,
    extract_features,
)

MODEL_SHA256 = "4daccbc9700dbb3cfced5045c6c92cebbd7e7acdcdc182f6f25bd54dd7493d8a"
MODEL_SIZE = 216363
TRAINING_SHA256 = "d3d080abc50f7b4aec5d0611a2927712a215a8f7170216b50e570bae269a00ca"
MODEL_RECORD_SHA256 = "ca25c789af038fd6cb3eae62f7884046a91381a6b269468cbf5de6969336d989"
MODEL_FORMAT = "aquaenhance-rf-tree-ensemble-v1"
TREE_COUNT = 200
MAX_TREE_NODES = 64


@dataclass(frozen=True)
class _Tree:
    left: tuple[int, ...]
    right: tuple[int, ...]
    feature: tuple[int, ...]
    threshold: tuple[float, ...]
    value: tuple[float, ...]

    def predict(self, x: np.ndarray) -> float:
        node = 0
        while self.left[node] != -1:
            # sklearn casts inputs to float32, then compares the converted
            # value against a float64 tree threshold.
            node = (
                self.left[node]
                if float(x[self.feature[node]]) <= self.threshold[node]
                else self.right[node]
            )
        return self.value[node]


def _parse_tree(data: dict) -> _Tree:
    if not isinstance(data, dict) or set(data) != {
        "left", "right", "feature", "threshold", "value",
    }:
        raise ValueError("Invalid tree structure.")
    columns = [data[name] for name in ("left", "right", "feature", "threshold", "value")]
    if not all(isinstance(col, list) for col in columns):
        raise ValueError("Invalid tree arrays.")
    size = len(columns[0])
    if not 1 <= size <= MAX_TREE_NODES or any(len(col) != size for col in columns):
        raise ValueError("Invalid tree size.")
    if any(type(x) is not int for col in columns[:3] for x in col):
        raise ValueError("Invalid tree indices.")
    if any(type(x) not in (int, float) or not isfinite(x)
           for col in columns[3:] for x in col):
        raise ValueError("Invalid tree numeric values.")
    left, right, feature, threshold, value = columns
    visited = set()
    stack = [0]
    while stack:
        node = stack.pop()
        if node in visited:
            raise ValueError("Invalid cyclic or shared tree node.")
        visited.add(node)
        if left[node] == right[node] == -1:
            if feature[node] != -2 or threshold[node] != -2:
                raise ValueError("Invalid leaf.")
        elif (0 <= feature[node] < len(FEATURE_NAMES)
              and node < left[node] < size and node < right[node] < size
              and left[node] != right[node]):
            stack.extend((left[node], right[node]))
        else:
            raise ValueError("Invalid tree edge.")
    if len(visited) != size:
        raise ValueError("Unreachable tree nodes.")
    return _Tree(tuple(left), tuple(right), tuple(feature),
                 tuple(map(float, threshold)), tuple(map(float, value)))


@dataclass(frozen=True)
class FrozenRFSelector:
    """Immutable predictor. Construct via load_frozen_selector."""

    _trees: tuple[_Tree, ...]

    def predict_delta(self, features: np.ndarray) -> float:
        x = np.asarray(features)
        if (x.shape != (len(FEATURE_NAMES),) or x.dtype.kind not in "fiu"
                or not np.isfinite(x).all()
                or np.any(np.abs(x.astype(np.float64)) > np.finfo(np.float32).max)):
            raise ValueError("Expected 18 finite numeric features.")
        x = x.astype(np.float32)
        total = 0.0
        for tree in self._trees:
            total += tree.predict(x)
        delta = total / len(self._trees)
        if not isfinite(delta):
            raise ValueError("Invalid model prediction.")
        return delta


def load_frozen_selector(path: Path | str) -> FrozenRFSelector:
    """Read the exact verified artifact from an operator-specified local file."""
    with Path(path).open("rb") as stream:
        raw = stream.read(MODEL_SIZE + 1)
    if len(raw) != MODEL_SIZE or sha256(raw).hexdigest() != MODEL_SHA256:
        raise ValueError("Adaptive model integrity check failed.")
    data = json.loads(raw)
    if (not isinstance(data, dict)
            or data.get("format") != MODEL_FORMAT
            or data.get("feature_names") != list(FEATURE_NAMES)
            or data.get("training_table_sha256") != TRAINING_SHA256
            or data.get("model_record_sha256") != MODEL_RECORD_SHA256
            or data.get("target") != "SSIM(M2C)-SSIM(A05)"
            or data.get("choice") != "positive -> M2C, otherwise A05"
            or data.get("rf_parameters") != {
                "n_estimators": 200, "min_samples_leaf": 8,
                "max_features": .8, "random_state": 20261222, "n_jobs": 1,
            }
            or data.get("matrices", {}).get("M2") != [list(row) for row in M2_MATRIX]
            or not isinstance(data.get("trees"), list)
            or len(data["trees"]) != TREE_COUNT):
        raise ValueError("Adaptive model schema mismatch.")
    return FrozenRFSelector(tuple(_parse_tree(tree) for tree in data["trees"]))


def select_method(delta: float) -> str:
    """Frozen rule: positive predicted SSIM gain selects M2C; ties select A05."""
    if not isfinite(delta):
        raise ValueError("Non-finite predicted delta.")
    return "M2C" if delta > 0 else "A05"


@dataclass(frozen=True)
class AdaptiveResult:
    image: np.ndarray
    method: str
    predicted_delta: float


def enhance_adaptive(raw: np.ndarray, selector: FrozenRFSelector) -> AdaptiveResult:
    """Extract raw features once, then execute only the selected candidate."""
    delta = selector.predict_delta(extract_features(raw))
    method = select_method(delta)
    image = enhance_m2c(raw) if method == "M2C" else enhance_a05(raw)
    return AdaptiveResult(image=image, method=method, predicted_delta=delta)
