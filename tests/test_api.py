"""HTTP, decode and worker lifecycle checks for the optional local API."""

import asyncio
import concurrent.futures
import http.client
import importlib.util
import io
import multiprocessing
import shutil
import socket
import threading
import time
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
import pytest

for dependency in ("fastapi", "httpx", "PIL"):
    if importlib.util.find_spec(dependency) is None:
        pytest.skip("API checks require .[dev,api] and httpx.", allow_module_level=True)

from fastapi.testclient import TestClient
from PIL import Image

from coral_reef.api.app import create_app
from coral_reef.api.contracts import ServiceLimits
from coral_reef.api.imaging import decode_image
from coral_reef.api.service import ProcessingService
from coral_reef.preprocessing.pipeline import PreprocessingConfig, preprocess_underwater

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def limits(tmp_path):
    return ServiceLimits(temp_parent=tmp_path, processing_seconds=10)


@pytest.fixture
def client(limits):
    with TestClient(create_app(limits), base_url="http://localhost") as session:
        yield session
    assert list(limits.temp_parent.iterdir()) == []


def decode(payload: bytes) -> np.ndarray:
    bgr = cv2.imdecode(np.frombuffer(payload, np.uint8), cv2.IMREAD_COLOR)
    assert bgr is not None
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def image_bytes(mode="RGB", fmt="PNG", size=(11, 7)) -> bytes:
    stream = io.BytesIO()
    Image.new(mode, size, 120).save(stream, format=fmt)
    return stream.getvalue()


@pytest.mark.parametrize(
    "strength,reference",
    [
        (0.5, "synthetic_direct_gamma_default.png"),
        (0.25, "synthetic_direct_gamma_wb025.png"),
    ],
)
def test_enhancement_is_full_resolution_and_frozen_pixel_identical(
    client, strength, reference
):
    response = client.post(
        f"/api/enhance?wb_strength={strength}",
        content=(FIXTURES / "synthetic_rgb.png").read_bytes(),
        headers={"Content-Type": "image/png"},
    )
    assert response.status_code == 200, (
        response.text[:200] if response.status_code != 200 else ""
    )
    actual = decode(response.content)
    expected = decode((FIXTURES / reference).read_bytes())
    np.testing.assert_array_equal(actual, expected)
    assert (
        int(response.headers["X-Image-Height"]),
        int(response.headers["X-Image-Width"]),
    ) == actual.shape[:2]
    assert response.headers["X-WB-Strength"] == str(strength)
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Content-Disposition"].endswith(
        'filename="aquaenhance.png"'
    )


def test_prepare_and_jpeg_enhancement_use_actual_decoded_pixels(client):
    payload = image_bytes(fmt="JPEG")
    prepared = client.post(
        "/api/prepare", content=payload, headers={"Content-Type": "image/jpeg"}
    )
    assert prepared.status_code == 200
    source = decode(prepared.content)
    assert source.shape == (7, 11, 3) and source.dtype == np.uint8
    response = client.post(
        "/api/enhance?wb_strength=0.25",
        content=payload,
        headers={"Content-Type": "image/jpeg"},
    )
    assert response.status_code == 200
    np.testing.assert_array_equal(
        decode(response.content),
        preprocess_underwater(source, PreprocessingConfig(wb_strength=0.25)),
    )


def test_prepare_does_not_enhance_and_strips_metadata(client):
    payload = (FIXTURES / "synthetic_rgb.png").read_bytes()
    response = client.post(
        "/api/prepare", content=payload, headers={"Content-Type": "image/png"}
    )
    assert response.status_code == 200
    np.testing.assert_array_equal(decode(response.content), decode(payload))
    assert "X-WB-Strength" not in response.headers


@pytest.mark.parametrize("value", ["nan", "inf", "-inf", "-0.01", "1.01", "text", ""])
def test_invalid_parameters_rejected_before_worker(client, value):
    service = client.app.state.processing_service
    original = service.run

    async def unexpected(*args):
        pytest.fail("Invalid strength reached image processing")

    service.run = unexpected
    try:
        response = client.post(
            f"/api/enhance?wb_strength={value}",
            content=b"invalid",
            headers={"Content-Type": "image/png"},
        )
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "wb_strength"
    finally:
        service.run = original


@pytest.mark.parametrize(
    "payload,media,status,code",
    [
        (b"", "image/png", 422, "empty_upload"),
        (b"broken png", "image/png", 422, "invalid_image"),
        (b"GIF89a", "image/gif", 415, "media_type"),
        (image_bytes(fmt="JPEG"), "image/png", 422, "format_mismatch"),
        (image_bytes()[:-12], "image/png", 422, "invalid_image"),
    ],
)
def test_invalid_files_have_structured_safe_errors(
    client, payload, media, status, code
):
    response = client.post(
        "/api/prepare", content=payload, headers={"Content-Type": media}
    )
    assert response.status_code == status
    error = response.json()["error"]
    assert error["code"] == code
    assert error["request_id"] == response.headers["X-Request-ID"]
    assert "Traceback" not in response.text and "/Users/" not in response.text


def test_byte_limit_declared_and_streamed(limits):
    small = replace(limits, max_upload_bytes=16)
    with TestClient(create_app(small), base_url="http://localhost") as client:
        declared = client.post(
            "/api/prepare", content=b"a" * 17, headers={"Content-Type": "image/png"}
        )
        streamed = client.post(
            "/api/prepare",
            content=iter([b"12345678", b"123456789"]),
            headers={"Content-Type": "image/png"},
        )
        assert declared.status_code == streamed.status_code == 413
        assert streamed.json()["error"]["code"] == "upload_limit"
    assert list(limits.temp_parent.iterdir()) == []


def test_decoded_pixel_limit_is_checked_before_decompression(limits):
    with TestClient(
        create_app(replace(limits, max_pixels=20)), base_url="http://localhost"
    ) as client:
        response = client.post(
            "/api/prepare",
            content=image_bytes(size=(5, 5)),
            headers={"Content-Type": "image/png"},
        )
        assert response.status_code == 413
        assert response.json()["error"]["code"] == "pixel_limit"


def test_orientation_and_alpha_are_normalized_consistently(tmp_path):
    oriented = Image.new("RGB", (4, 7), (12, 67, 130))
    exif = Image.Exif()
    exif[274] = 6
    jpg = tmp_path / "orientation.jpg"
    oriented.save(jpg, exif=exif)
    assert decode_image(jpg, "image/jpeg", 100).shape == (4, 7, 3)
    rgba = tmp_path / "alpha.png"
    Image.new("RGBA", (2, 3), (20, 40, 60, 0)).save(rgba)
    assert np.all(decode_image(rgba, "image/png", 100) == 255)


def test_animated_and_high_bit_depth_png_are_intentionally_rejected(client):
    animation = io.BytesIO()
    first = Image.new("RGB", (4, 4), "red")
    first.save(
        animation,
        format="PNG",
        save_all=True,
        append_images=[Image.new("RGB", (4, 4), "blue")],
        duration=100,
    )
    response = client.post(
        "/api/prepare",
        content=animation.getvalue(),
        headers={"Content-Type": "image/png"},
    )
    assert (
        response.status_code == 422
        and response.json()["error"]["code"] == "animated_image"
    )
    response = client.post(
        "/api/prepare",
        content=image_bytes(mode="I;16"),
        headers={"Content-Type": "image/png"},
    )
    assert (
        response.status_code == 422 and response.json()["error"]["code"] == "bit_depth"
    )


def slow_worker(source, output, media_type, max_pixels, strength, channel, **kwargs):
    time.sleep(30)


def broken_worker(source, output, media_type, max_pixels, strength, channel):
    channel.send({"ok": False, "internal": "SyntheticFailure"})
    channel.close()


@pytest.mark.parametrize("worker,expected", [(slow_worker, 504), (broken_worker, 500)])
def test_failed_worker_is_terminated_and_private_files_are_removed(
    limits, worker, expected
):
    configured = replace(
        limits, processing_seconds=0.5 if worker is slow_worker else 10
    )
    service = ProcessingService(configured, worker=worker)
    before = {p.pid for p in multiprocessing.active_children()}
    with TestClient(
        create_app(configured, service), base_url="http://localhost"
    ) as client:
        response = client.post(
            "/api/prepare", content=image_bytes(), headers={"Content-Type": "image/png"}
        )
        assert response.status_code == expected
        if expected == 504:
            assert response.json()["error"]["code"] == "processing_timeout"
        assert "SyntheticFailure" not in response.text
    assert list(limits.temp_parent.iterdir()) == []
    assert service.active == 0
    assert {p.pid for p in multiprocessing.active_children()} <= before


@pytest.mark.parametrize(
    "endpoint,model_env",
    [
        ("/api/classify", "AQUAENHANCE_CLASSIFIER_MODEL_PATH"),
        ("/api/classify/bhd", "AQUAENHANCE_BHD_MODEL_PATH"),
    ],
)
def test_classification_timeout_has_its_own_deadline(
    limits, monkeypatch, endpoint, model_env
):
    monkeypatch.delenv("RENDER_EXTERNAL_HOSTNAME", raising=False)
    monkeypatch.setenv(model_env, "private-checkpoint.pt")
    configured = replace(limits, processing_seconds=10, classification_seconds=0.5)
    service = ProcessingService(configured, worker=slow_worker)
    before = {p.pid for p in multiprocessing.active_children()}
    with TestClient(
        create_app(configured, service), base_url="http://localhost"
    ) as session:
        response = session.post(
            endpoint, content=image_bytes(), headers={"Content-Type": "image/png"}
        )
    assert response.status_code == 504
    assert response.json()["error"]["code"] == "classification_timeout"
    assert "küçük" not in response.text
    assert service.active == 0
    assert list(limits.temp_parent.iterdir()) == []
    assert {p.pid for p in multiprocessing.active_children()} <= before


def test_concurrent_admission_rejects_a_second_real_request(limits):
    configured = replace(limits, processing_seconds=1)
    service = ProcessingService(configured, worker=slow_worker)
    with (
        TestClient(
            create_app(configured, service), base_url="http://localhost"
        ) as client,
        concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool,
    ):
        first = pool.submit(
            client.post,
            "/api/prepare",
            content=image_bytes(),
            headers={"Content-Type": "image/png"},
        )
        deadline = time.monotonic() + 5
        while service.active == 0 and time.monotonic() < deadline:
            time.sleep(0.005)
        assert service.active == 1
        response = client.post(
            "/api/prepare",
            content=image_bytes(),
            headers={"Content-Type": "image/png"},
        )
        assert response.status_code == 429
        assert response.headers["Retry-After"] == "1"
        assert first.result(timeout=5).status_code == 504
    assert service.active == 0
    assert list(limits.temp_parent.iterdir()) == []


def test_slow_upload_deadline_cleans_private_resources(limits):
    class SlowRequest:
        async def stream(self):
            yield b"start"
            await asyncio.sleep(10)

    async def scenario():
        from coral_reef.api.contracts import ImageRequestError

        service = ProcessingService(replace(limits, upload_seconds=0.03))
        with pytest.raises(ImageRequestError) as caught:
            await service.run(SlowRequest(), "image/png", None)
        assert caught.value.code == "upload_timeout"
        assert caught.value.status == 408
        assert service.active == 0

    asyncio.run(scenario())
    assert list(limits.temp_parent.iterdir()) == []


def test_task_cancellation_cleans_worker_and_request_directory(limits):
    class LocalRequest:
        async def stream(self):
            yield image_bytes()

        async def receive(self):
            await asyncio.Future()

    async def scenario():
        service = ProcessingService(limits, worker=slow_worker)
        task = asyncio.create_task(service.run(LocalRequest(), "image/png", None))
        await asyncio.sleep(0.2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert service.active == 0

    asyncio.run(scenario())
    assert list(limits.temp_parent.iterdir()) == []


def test_origin_host_and_user_paths_are_not_accepted(client):
    assert (
        client.post(
            "/api/prepare",
            content=b"x",
            headers={
                "Origin": "https://untrusted.invalid",
                "Content-Type": "image/png",
            },
        ).status_code
        == 403
    )
    assert (
        client.get("/api/health", headers={"Host": "untrusted.invalid"}).status_code
        == 400
    )
    response = client.post(
        "/api/enhance?path=/private/file",
        content=b"x",
        headers={"Content-Type": "image/png"},
    )
    assert response.status_code == 400
    assert client.get("/api/health").json() == {"status": "ok"}


def test_worker_exit_does_not_discard_a_result_that_just_became_ready(
    monkeypatch, limits
):
    """Model a pipe becoming readable between poll() and process.is_alive()."""
    from coral_reef.api import service as service_module

    class ResultPipe:
        polls = 0

        def poll(self):
            self.polls += 1
            return self.polls > 1

        def recv(self):
            return {"ok": True, "width": 11, "height": 7}

        def close(self):
            pass

    class SendPipe:
        def close(self):
            pass

    class FinishedProcess:
        def start(self):
            pass

        def is_alive(self):
            return False

        def join(self, timeout):
            pass

        def close(self):
            pass

    class Context:
        def Pipe(self, duplex):
            return ResultPipe(), SendPipe()

        def Process(self, **kwargs):
            return FinishedProcess()

    class ConnectedRequest:
        async def receive(self):
            await asyncio.Future()

    monkeypatch.setattr(
        service_module.multiprocessing, "get_context", lambda kind: Context()
    )
    service = ProcessingService(limits)
    result = asyncio.run(
        service._process(
            ConnectedRequest(),
            Path("internal-input"),
            Path("internal-output"),
            "image/png",
            0.5,
        )
    )
    assert result == {"ok": True, "width": 11, "height": 7}


@pytest.mark.parametrize("channels", [3, 4], ids=["rgb16", "rgba16"])
def test_png_source_bit_depth_is_rejected_before_normalization(
    client, monkeypatch, tmp_path_factory, channels
):
    from coral_reef.api import imaging
    from coral_reef.api.contracts import ImageRequestError

    success, encoded = cv2.imencode(
        ".png", np.full((3, 4, channels), 12345, dtype=np.uint16)
    )
    assert success
    payload = encoded.tobytes()
    assert payload[24] == 16
    response = client.post(
        "/api/prepare", content=payload, headers={"Content-Type": "image/png"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "bit_depth"

    source = tmp_path_factory.mktemp("source16") / "source16.png"
    source.write_bytes(payload)

    def unexpected_conversion(*args, **kwargs):
        pytest.fail("Unsupported source depth reached pixel normalization.")

    monkeypatch.setattr(imaging.ImageOps, "exif_transpose", unexpected_conversion)
    with pytest.raises(ImageRequestError) as rejected:
        imaging.decode_image(source, "image/png", 100)
    assert rejected.value.code == "bit_depth"


def test_internal_provenance_is_preserved_but_not_public(tmp_path):
    root = Path(__file__).resolve().parents[1]
    build = tmp_path / "build"
    shutil.copytree(root / "apps/web/public", build)
    (build / "index.html").write_text("<!doctype html><title>Test</title>")
    with TestClient(create_app(frontend=build), base_url="http://localhost") as client:
        for path in (
            "/assets/OCEAN_PROVENANCE.md",
            "/OCEAN_PROVENANCE.md",
            "/docs/API.md",
            "/AGENTS.md",
            "/artifacts/qa/task12/preservation-final.json",
        ):
            assert client.get(path).status_code == 404, path
        for name in ("ocean.webp", "favicon.png", "original.png"):
            assert client.get(f"/assets/{name}").status_code == 200
    assert (root / "apps/web/OCEAN_PROVENANCE.md").is_file()
    assert (root / "apps/demo/assets/PROVENANCE.md").is_file()


def disconnect_sensitive_worker(
    source, output, media_type, max_pixels, strength, channel
):
    from coral_reef.api.worker import process_image

    directory = Path(source).parent.parent
    (directory / "started.pid").write_text(str(multiprocessing.current_process().pid))
    time.sleep(2)
    (directory / "completed").write_text("completed")
    process_image(source, output, media_type, max_pixels, strength, channel)


def test_disconnected_client_terminates_worker_and_releases_slot(tmp_path):
    if importlib.util.find_spec("uvicorn") is None:
        pytest.skip("Real HTTP disconnect validation requires the api extra (uvicorn).")
    import uvicorn

    uploads = tmp_path / "uploads"
    uploads.mkdir()
    limits = ServiceLimits(temp_parent=uploads, processing_seconds=5)
    service = ProcessingService(limits)
    original_worker = service.worker
    service.worker = disconnect_sensitive_worker
    application = create_app(limits, service)
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(8)
    port = listener.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(
            application,
            access_log=False,
            log_level="error",
            limit_concurrency=8,
            timeout_keep_alive=2,
        )
    )
    thread = threading.Thread(
        target=lambda: server.run(sockets=[listener]), daemon=True
    )
    thread.start()
    connection = None
    try:
        deadline = time.monotonic() + 5
        while not server.started:
            assert thread.is_alive() and time.monotonic() < deadline
            time.sleep(0.01)
        payload = image_bytes()
        connection = socket.create_connection(("127.0.0.1", port), timeout=3)
        headers = (
            f"POST /api/prepare HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
            f"Content-Type: image/png\r\nContent-Length: {len(payload)}\r\n\r\n"
        ).encode()
        connection.sendall(headers + payload)
        deadline = time.monotonic() + 5
        while not (uploads / "started.pid").exists():
            assert time.monotonic() < deadline
            time.sleep(0.01)
        worker_pid = int((uploads / "started.pid").read_text())
        connection.shutdown(socket.SHUT_RDWR)
        connection.close()
        connection = None
        deadline = time.monotonic() + 1
        while service.active and time.monotonic() < deadline:
            time.sleep(0.01)
        assert service.active == 0, "Disconnected request retained its processing slot."
        assert not (uploads / "completed").exists(), (
            "Abandoned worker completed its job."
        )
        assert not list(uploads.glob("aqua-request-*"))
        assert worker_pid not in {
            process.pid for process in multiprocessing.active_children()
        }

        service.worker = original_worker
        second = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            second.request(
                "POST",
                "/api/prepare",
                body=payload,
                headers={"Content-Type": "image/png"},
            )
            response = second.getresponse()
            assert response.status == 200
            assert decode(response.read()).shape == (7, 11, 3)
        finally:
            second.close()
        assert service.active == 0
        assert not list(uploads.glob("aqua-request-*"))
    finally:
        if connection is not None:
            connection.close()
        server.should_exit = True
        thread.join(timeout=7)
        listener.close()
    assert not thread.is_alive()
