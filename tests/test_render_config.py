"""Deployment configuration checks without changing the local API contract."""

import importlib.util

import pytest

for dependency in ("fastapi", "httpx", "PIL"):
    if importlib.util.find_spec(dependency) is None:
        pytest.skip("API checks require .[dev,api].", allow_module_level=True)

from fastapi.testclient import TestClient

from coral_reef.api.app import create_app


def test_render_host_origin_and_resource_limits(monkeypatch):
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "example.onrender.com")
    app = create_app()
    limits = app.state.processing_service.limits
    assert limits.max_pixels == 2_000_000
    assert limits.max_upload_bytes == 8 * 1024 * 1024
    with TestClient(app, base_url="https://example.onrender.com") as client:
        assert client.get("/api/health").status_code == 200
        assert (
            client.get("/api/health", headers={"Host": "invalid.example"}).status_code
            == 400
        )
        assert (
            client.post(
                "/api/prepare", headers={"Origin": "https://invalid.example"}
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/prepare", headers={"Origin": "https://example.onrender.com"}
            ).status_code
            == 415
        )


def test_local_defaults_unchanged(monkeypatch):
    monkeypatch.delenv("RENDER_EXTERNAL_HOSTNAME", raising=False)
    app = create_app()
    limits = app.state.processing_service.limits
    assert limits.max_pixels == 12_000_000
    assert limits.max_upload_bytes == 40 * 1024 * 1024
    with TestClient(app, base_url="http://localhost") as client:
        assert client.get("/api/health").status_code == 200
        assert (
            client.get(
                "/api/health", headers={"Host": "example.onrender.com"}
            ).status_code
            == 400
        )


def test_adaptive_endpoint_preserves_render_security_and_fails_closed(monkeypatch):
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "example.onrender.com")
    monkeypatch.delenv("AQUAENHANCE_ADAPTIVE_MODEL_PATH", raising=False)
    with TestClient(create_app(), base_url="https://example.onrender.com") as client:
        endpoint = "/api/enhance/adaptive"
        headers = {
            "Content-Type": "image/png",
            "Origin": "https://example.onrender.com",
        }
        assert (
            client.post(
                endpoint, headers={**headers, "Origin": "https://invalid.example"}
            ).status_code
            == 403
        )
        assert (
            client.post(
                endpoint,
                headers={**headers, "Content-Length": str(8 * 1024 * 1024 + 1)},
            ).status_code
            == 413
        )
        response = client.post(endpoint, headers=headers, content=b"image")
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "adaptive_unavailable"
        assert client.get("/api/health").json() == {"status": "ok"}
        for path in (
            "/adaptive_rf_model.json",
            "/assets/adaptive_rf_model.json",
            "/etc/secrets/adaptive_rf_model.json",
        ):
            assert client.get(path).status_code == 404
