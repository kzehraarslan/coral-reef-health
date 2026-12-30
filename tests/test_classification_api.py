"""Local-only classifier endpoint and genuine checkpoint integration."""

import io
import os
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("PIL")

from fastapi.testclient import TestClient
from PIL import Image

from coral_reef.api.app import create_app
from coral_reef.api.contracts import ServiceLimits

ENDPOINT = "/api/classify"
KEY = "AQUAENHANCE_CLASSIFIER_MODEL_PATH"
HEADERS = {"Content-Type": "image/png"}


@pytest.fixture
def image():
    rgb = np.random.default_rng(42).integers(0, 256, (81, 173, 3), np.uint8)
    stream = io.BytesIO()
    Image.fromarray(rgb).save(stream, format="PNG")
    return rgb, stream.getvalue()


@pytest.mark.parametrize("mode", ["unset", "missing", "tampered"])
def test_unavailable(monkeypatch, tmp_path, image, mode):
    monkeypatch.delenv(KEY, raising=False)
    if mode != "unset":
        path = tmp_path / "private.pt"
        if mode == "tampered":
            path.write_bytes(b"wrong")
        monkeypatch.setenv(KEY, str(path))
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    app = create_app(ServiceLimits(temp_parent=uploads))
    with TestClient(app, base_url="http://localhost") as client:
        response = client.post(ENDPOINT, content=image[1], headers=HEADERS)
        assert response.status_code == 503, response.text
        assert response.json()["error"]["code"] == "classifier_unavailable"
        assert "private.pt" not in response.text
        assert response.headers["Cache-Control"] == "no-store"
        assert (
            client.post("/api/enhance", content=image[1], headers=HEADERS).status_code
            == 200
        )
    assert not list(uploads.iterdir())


def test_request_contract(monkeypatch, tmp_path, image):
    monkeypatch.delenv(KEY, raising=False)
    with TestClient(
        create_app(ServiceLimits(temp_parent=tmp_path)), base_url="http://localhost"
    ) as client:
        assert (
            client.post(
                ENDPOINT + "?model_path=secret", content=image[1], headers=HEADERS
            ).status_code
            == 400
        )
        assert client.post(ENDPOINT, content=b"bad").status_code == 415
        assert (
            client.post(
                ENDPOINT,
                content=image[1],
                headers={**HEADERS, "Origin": "https://example.com"},
            ).status_code
            == 403
        )
    assert not list(tmp_path.iterdir())


def test_render_refuses_classifier(monkeypatch, image):
    monkeypatch.setenv(KEY, "/private/model.pt")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "demo.onrender.com")
    with TestClient(create_app(), base_url="https://demo.onrender.com") as client:
        assert (
            client.post(ENDPOINT, content=image[1], headers=HEADERS).status_code == 503
        )


def test_real_checkpoint_endpoint(monkeypatch, tmp_path, image):
    path = os.environ.get("AQUAENHANCE_TEST_CLASSIFIER_PATH")
    if not path:
        pytest.skip("Private checkpoint not supplied.")
    torch = pytest.importorskip("torch")
    pytest.importorskip("timm")
    from coral_reef.classification.inference import load_classifier

    torch.set_num_threads(1)
    monkeypatch.setenv(KEY, str(Path(path).resolve()))
    expected = asdict(load_classifier(path).predict(image[0]))
    app = create_app(ServiceLimits(temp_parent=tmp_path, processing_seconds=30))
    with TestClient(app, base_url="http://localhost") as client:
        response = client.post(ENDPOINT, content=image[1], headers=HEADERS)
        assert response.status_code == 200, response.text
        assert response.headers["Cache-Control"] == "no-store"
        actual = response.json()
        assert actual.keys() == expected.keys()
        assert actual["label"] == expected["label"]
        assert actual["model_id"] == expected["model_id"]
        assert actual["score_bleached"] == pytest.approx(
            expected["score_bleached"], abs=1e-7
        )
        assert actual["score_healthy"] == pytest.approx(
            expected["score_healthy"], abs=1e-7
        )
        assert client.post(ENDPOINT, content=b"bad", headers=HEADERS).status_code == 422
        assert client.post(ENDPOINT, content=b"", headers=HEADERS).status_code == 422
    assert not list(tmp_path.iterdir())
