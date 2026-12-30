"""Regression and fail-closed checks for the optional adaptive endpoint."""

import importlib.util
import io
import os
from pathlib import Path

import cv2
import numpy as np
import pytest

for dependency in ("fastapi", "httpx", "PIL"):
    if importlib.util.find_spec(dependency) is None:
        pytest.skip("API checks require .[dev,api].", allow_module_level=True)

from fastapi.testclient import TestClient
from PIL import Image

from coral_reef.api.app import create_app
from coral_reef.api.contracts import ServiceLimits
from coral_reef.preprocessing.adaptive_selector import (
    enhance_adaptive,
    load_frozen_selector,
)

ENDPOINT = "/api/enhance/adaptive"
HEADERS = {"Content-Type": "image/png"}


@pytest.fixture
def png():
    rgb = np.random.default_rng(42).integers(0, 256, (64, 96, 3), dtype=np.uint8)
    stream = io.BytesIO()
    Image.fromarray(rgb).save(stream, format="PNG")
    return rgb, stream.getvalue()


@pytest.fixture
def limits(tmp_path):
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    return ServiceLimits(temp_parent=uploads, processing_seconds=15)


@pytest.mark.parametrize("mode", ["unset", "missing", "tampered"])
def test_unavailable_model_never_falls_back(monkeypatch, tmp_path, limits, png, mode):
    key = "AQUAENHANCE_ADAPTIVE_MODEL_PATH"
    monkeypatch.delenv(key, raising=False)
    if mode != "unset":
        path = tmp_path / "private-model.json"
        if mode == "tampered":
            path.write_text("{}")
        monkeypatch.setenv(key, str(path))
    with TestClient(create_app(limits), base_url="http://localhost") as client:
        response = client.post(ENDPOINT, content=png[1], headers=HEADERS)
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "adaptive_unavailable"
        assert "private-model" not in response.text
        assert response.headers["Cache-Control"] == "no-store"
        assert client.get("/api/health").json() == {"status": "ok"}
        legacy = client.post("/api/enhance", content=png[1], headers=HEADERS)
        assert legacy.status_code == 200
        assert legacy.headers["X-WB-Strength"] == "0.5"
        assert "X-Enhancement-Method" not in legacy.headers
    assert list(limits.temp_parent.iterdir()) == []


def test_adaptive_rejects_user_parameters_and_media(monkeypatch, limits, png):
    monkeypatch.delenv("AQUAENHANCE_ADAPTIVE_MODEL_PATH", raising=False)
    with TestClient(create_app(limits), base_url="http://localhost") as client:
        for query in ("?wb_strength=0.5", "?model_path=x", "?method=M2C"):
            response = client.post(ENDPOINT + query, content=png[1], headers=HEADERS)
            assert response.status_code == 400
        assert client.post(ENDPOINT, content=b"abc").status_code == 415
    assert list(limits.temp_parent.iterdir()) == []


def test_verified_model_matches_core(monkeypatch, limits, png):
    # Operator-only artifact; never commit it or make the public test depend on it.
    model = os.environ.get("AQUAENHANCE_TEST_MODEL_PATH")
    if not model:
        pytest.skip("Private verified model not supplied.")
    model = str(Path(model).resolve())
    monkeypatch.setenv("AQUAENHANCE_ADAPTIVE_MODEL_PATH", model)
    expected = enhance_adaptive(png[0], load_frozen_selector(model))
    with TestClient(create_app(limits), base_url="http://localhost") as client:
        response = client.post(ENDPOINT, content=png[1], headers=HEADERS)
        assert response.status_code == 200, response.text[:200]
        assert response.headers["X-Enhancement-Method"] == expected.method
        assert (
            float(response.headers["X-Predicted-SSIM-Delta"])
            == expected.predicted_delta
        )
        assert response.headers["X-Image-Width"] == "96"
        assert response.headers["X-Image-Height"] == "64"
        assert "X-WB-Strength" not in response.headers
        bgr = cv2.imdecode(np.frombuffer(response.content, np.uint8), cv2.IMREAD_COLOR)
        np.testing.assert_array_equal(
            cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), expected.image
        )
        assert (
            client.post(ENDPOINT, content=b"not an image", headers=HEADERS).status_code
            == 422
        )
    assert list(limits.temp_parent.iterdir()) == []
