"""Frozen BHD three-class model and local API regression tests."""

import io
import os
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pytest

from coral_reef.api.app import create_app
from coral_reef.api.contracts import ServiceLimits

pytest.importorskip("httpx")
from fastapi.testclient import TestClient
from PIL import Image

KEY = "AQUAENHANCE_BHD_MODEL_PATH"
ENDPOINT = "/api/classify/bhd"
HEADERS = {"Content-Type": "image/png"}


@pytest.fixture
def photo():
    rgb = np.random.default_rng(42).integers(0, 256, (81, 173, 3), np.uint8)
    stream = io.BytesIO()
    Image.fromarray(rgb).save(stream, format="PNG")
    return rgb, stream.getvalue()


@pytest.mark.parametrize("mode", ["unset", "missing", "tampered"])
def test_bhd_unavailable(monkeypatch, tmp_path, photo, mode):
    monkeypatch.delenv(KEY, raising=False)
    if mode != "unset":
        path = tmp_path / "private.pt"
        if mode == "tampered":
            path.write_bytes(b"wrong")
        monkeypatch.setenv(KEY, str(path))
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    with TestClient(
        create_app(ServiceLimits(temp_parent=uploads)), base_url="http://localhost"
    ) as client:
        response = client.post(ENDPOINT, content=photo[1], headers=HEADERS)
        assert response.status_code == 503, response.text
        assert response.json()["error"]["code"] == "classifier_unavailable"
        assert "private.pt" not in response.text
        assert (
            client.post("/api/enhance", content=photo[1], headers=HEADERS).status_code
            == 200
        )
    assert not list(uploads.iterdir())


def test_bhd_contract_and_render(monkeypatch, photo):
    monkeypatch.delenv(KEY, raising=False)
    with TestClient(create_app(), base_url="http://localhost") as client:
        assert (
            client.post(
                ENDPOINT + "?model_path=x", content=photo[1], headers=HEADERS
            ).status_code
            == 400
        )
        assert client.post(ENDPOINT, content=b"bad").status_code == 415
        assert (
            client.post(
                ENDPOINT,
                content=photo[1],
                headers={**HEADERS, "Origin": "https://example.com"},
            ).status_code
            == 403
        )
    monkeypatch.setenv(KEY, "/private/model.pt")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "demo.onrender.com")
    with TestClient(create_app(), base_url="https://demo.onrender.com") as client:
        assert (
            client.post(ENDPOINT, content=photo[1], headers=HEADERS).status_code == 503
        )


def test_bhd_rejects_unverified_weights(tmp_path, monkeypatch):
    torch = pytest.importorskip("torch")
    pytest.importorskip("timm")
    from coral_reef.classification import bhd

    path = tmp_path / "wrong.pt"
    path.write_bytes(b"wrong")
    monkeypatch.setattr(bhd, "MODEL_SIZE", len(path.read_bytes()))

    def forbidden(*args, **kwargs):
        pytest.fail("Unverified file reached deserialization")

    monkeypatch.setattr(torch, "load", forbidden)
    with pytest.raises(ValueError, match="integrity"):
        bhd.load_bhd_classifier(path)


@pytest.mark.parametrize(
    "logits,label",
    [
        ([3, 1, 2], "bleached"),
        ([1, 3, 2], "dead"),
        ([1, 2, 3], "healthy"),
        ([0, 0, 0], "bleached"),
    ],
)
def test_bhd_class_order(logits, label):
    torch = pytest.importorskip("torch")
    pytest.importorskip("timm")
    from coral_reef.classification.bhd import FrozenBHDClassifier

    class Fixed(torch.nn.Module):
        def forward(self, x):
            return torch.tensor([logits], dtype=torch.float32)

    result = FrozenBHDClassifier(Fixed()).predict(np.zeros((8, 12, 3), np.uint8))
    assert result.label == label
    assert (
        result.score_bleached + result.score_dead + result.score_healthy
        == pytest.approx(1)
    )


def test_real_bhd_checkpoint_reference_and_api(monkeypatch, tmp_path, photo):
    path = os.environ.get("AQUAENHANCE_TEST_BHD_MODEL_PATH")
    if not path:
        pytest.skip("Private BHD weights not supplied")
    torch = pytest.importorskip("torch")
    timm = pytest.importorskip("timm")
    from torch import nn
    from torchvision import transforms

    from coral_reef.classification.bhd import CLASSES, load_bhd_classifier

    torch.set_num_threads(1)
    model = load_bhd_classifier(path)
    # Independent transcription of the original notebook architecture.
    backbone = timm.create_model(
        "efficientnet_b3", pretrained=False, num_classes=0, global_pool="avg"
    )
    head = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(backbone.num_features, 256),
        nn.ReLU(inplace=True),
        nn.Dropout(0.3),
        nn.Linear(256, 3),
    )
    reference = nn.Module()
    reference.add_module("backbone", backbone)
    reference.add_module("classifier", head)
    state = torch.load(path, map_location="cpu", weights_only=True)
    reference.load_state_dict(state["model"], strict=True)
    reference.eval()
    transform = transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )
    with torch.inference_mode():
        logits = head(backbone(transform(Image.fromarray(photo[0])).unsqueeze(0)))
        scores = logits.softmax(1)[0].tolist()
    expected = asdict(model.predict(photo[0]))
    assert expected["label"] == CLASSES[logits.argmax(1).item()]
    for label, score in zip(CLASSES, scores):
        assert expected["score_" + label] == pytest.approx(score, abs=1e-7)
    monkeypatch.setenv(KEY, str(Path(path).resolve()))
    monkeypatch.delenv("AQUAENHANCE_CLASSIFIER_MODEL_PATH", raising=False)
    with TestClient(
        create_app(ServiceLimits(temp_parent=tmp_path)), base_url="http://localhost"
    ) as client:
        response = client.post(ENDPOINT, content=photo[1], headers=HEADERS)
        assert response.status_code == 200, response.text
        actual = response.json()
        assert actual.keys() == expected.keys()
        for k, v in expected.items():
            assert actual[k] == (
                pytest.approx(v, abs=1e-7) if isinstance(v, float) else v
            )
        assert (
            client.post("/api/classify", content=photo[1], headers=HEADERS).status_code
            == 503
        )
        assert client.post(ENDPOINT, content=b"bad", headers=HEADERS).status_code == 422
    assert not list(tmp_path.iterdir())


def test_gradcam_known_feature_map_and_no_parameter_gradients():
    torch = pytest.importorskip("torch")
    pytest.importorskip("timm")
    pytest.importorskip("cv2")
    from torch import nn
    from coral_reef.classification.bhd import FrozenBHDClassifier

    class Backbone(nn.Module):
        def forward_features(self, x):
            return torch.tensor([[[[0., 1.], [2., 4.]]]])

        def forward_head(self, x):
            return x.mean(dim=(2, 3))

        def forward(self, x):
            return self.forward_head(self.forward_features(x))

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.backbone = Backbone()
            self.classifier = nn.Linear(1, 3, bias=False)
            with torch.no_grad():
                self.classifier.weight.copy_(torch.tensor([[0.], [1.], [-1.]]))

        def forward(self, x):
            return self.classifier(self.backbone(x))

    net = Net()
    model = FrozenBHDClassifier(net)
    raw = np.zeros((80, 160, 3), np.uint8)
    before = model.predict(raw)
    label, overlay = model.explain(raw)
    assert label == before.label == "dead"
    assert overlay.shape == raw.shape and overlay.dtype == np.uint8
    assert overlay[0, 0, 2] > overlay[0, 0, 0]  # low = blue
    assert overlay[-1, -1, 0] > overlay[-1, -1, 2]  # high = red
    assert all(p.grad is None for p in net.parameters())
    assert model.predict(raw) == before
    with torch.no_grad():
        net.classifier.weight.zero_()
    with pytest.raises(ValueError, match="positive activation"):
        model.explain(raw)


def test_gradcam_endpoint_guards(monkeypatch, photo):
    monkeypatch.delenv(KEY, raising=False)
    endpoint = ENDPOINT + "/gradcam"
    with TestClient(create_app(), base_url="http://localhost") as client:
        assert client.post(endpoint, content=photo[1], headers=HEADERS).status_code == 503
        assert client.post(endpoint + "?label=dead", content=photo[1], headers=HEADERS).status_code == 400
        assert client.post(endpoint, content=photo[1]).status_code == 415
        assert client.post(endpoint, content=photo[1], headers={**HEADERS, "Origin": "https://example.com"}).status_code == 403
    monkeypatch.setenv(KEY, "/private/model.pt")
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "demo.onrender.com")
    with TestClient(create_app(), base_url="https://demo.onrender.com") as client:
        assert client.post(endpoint, content=photo[1], headers=HEADERS).status_code == 503


def test_real_bhd_gradcam_api(monkeypatch, tmp_path):
    path = os.environ.get("AQUAENHANCE_TEST_BHD_MODEL_PATH")
    if not path:
        pytest.skip("Private BHD weights not supplied")
    pytest.importorskip("torch")
    pytest.importorskip("timm")
    monkeypatch.setenv(KEY, str(Path(path).resolve()))
    samples = Path(__file__).resolve().parents[1] / "apps/web/public/assets"
    with TestClient(create_app(ServiceLimits(temp_parent=tmp_path)), base_url="http://localhost") as client:
        for name in ("reef-150.png", "reef-642.png", "reef-450.png"):
            payload = (samples / name).read_bytes()
            prediction = client.post(ENDPOINT, content=payload, headers=HEADERS)
            assert prediction.status_code == 200, prediction.text
            result = client.post(ENDPOINT + "/gradcam", content=payload, headers=HEADERS)
            assert result.status_code == 200, result.text
            assert result.headers["X-Target-Class"] == prediction.json()["label"]
            assert result.headers["X-Model-ID"] == prediction.json()["model_id"]
            assert result.headers["Cache-Control"] == "no-store"
            with Image.open(io.BytesIO(result.content)) as overlay:
                assert overlay.size == (227, 227)
                assert overlay.mode == "RGB"
            assert not list(tmp_path.iterdir())
