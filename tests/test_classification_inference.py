"""Optional classifier tests; private checkpoint is never committed."""

import os
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torchvision")
timm = pytest.importorskip("timm")

from PIL import Image
from torch import nn
from torchvision import transforms

from coral_reef.classification import inference


def test_wrong_checkpoint_rejected_before_deserialization(tmp_path, monkeypatch):
    path = tmp_path / "invalid.pt"
    path.write_bytes(b"not a checkpoint")

    def forbidden(*args, **kwargs):
        pytest.fail("Unverified checkpoint must not reach deserialization")

    monkeypatch.setattr(torch, "load", forbidden)
    with pytest.raises(ValueError, match="integrity"):
        inference.load_classifier(path)
    monkeypatch.setattr(inference, "MODEL_SIZE", len(path.read_bytes()))
    with pytest.raises(ValueError, match="integrity"):
        inference.load_classifier(path)


def reference_transform(rgb):
    return transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )(Image.fromarray(rgb)).unsqueeze(0)


def test_exact_transform_and_immutable_input():
    rgb = np.random.default_rng(42).integers(0, 256, (81, 173, 3), dtype=np.uint8)
    original = rgb.copy()
    actual = inference.preprocess_rgb(rgb)
    torch.testing.assert_close(actual, reference_transform(rgb), rtol=0, atol=0)
    assert actual.shape == (1, 3, 224, 224)
    assert actual.dtype == torch.float32
    np.testing.assert_array_equal(rgb, original)


@pytest.mark.parametrize(
    "rgb",
    [
        np.zeros((2, 2), np.uint8),
        np.zeros((2, 2, 4), np.uint8),
        np.zeros((0, 2, 3), np.uint8),
        np.zeros((2, 2, 3), np.float32),
    ],
)
def test_invalid_rgb(rgb):
    with pytest.raises(ValueError):
        inference.preprocess_rgb(rgb)


class FixedLogits(nn.Module):
    def __init__(self, logits):
        super().__init__()
        self.logits = torch.tensor([logits], dtype=torch.float32)

    def forward(self, x):
        return self.logits


@pytest.mark.parametrize(
    ("logits", "label"),
    [([2, 1], "bleached"), ([1, 2], "healthy"), ([0, 0], "bleached")],
)
def test_label_and_scores(logits, label):
    model = inference.FrozenClassifier(FixedLogits(logits))
    result = model.predict(np.zeros((12, 8, 3), np.uint8))
    assert result.model_id == inference.MODEL_ID
    assert result.label == label
    assert result.score_bleached + result.score_healthy == pytest.approx(1)


def test_nonfinite_logits_fail():
    model = inference.FrozenClassifier(FixedLogits([float("nan"), 1]))
    with pytest.raises(ValueError, match="logits"):
        model.predict(np.zeros((12, 8, 3), np.uint8))


def test_real_checkpoint_matches_notebook_reference():
    path = os.environ.get("AQUAENHANCE_TEST_CLASSIFIER_PATH")
    if not path:
        pytest.skip("Private checkpoint was not provided")
    model = inference.load_classifier(Path(path))
    # Transcribed independent reference from notebook 24's Net definition.
    backbone = timm.create_model(
        "efficientnet_b3", pretrained=False, num_classes=0, global_pool="avg"
    )
    head = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(backbone.num_features, 256),
        nn.ReLU(inplace=True),
        nn.Dropout(0.3),
        nn.Linear(256, 2),
    )
    reference = nn.Module()
    reference.add_module("backbone", backbone)
    reference.add_module("classifier", head)
    state = torch.load(path, map_location="cpu", weights_only=True)
    reference.load_state_dict(state["model"], strict=True)
    reference.eval()
    for rgb in [
        np.random.default_rng(42).integers(0, 256, (227, 227, 3), dtype=np.uint8),
        np.full((224, 256, 3), [18, 105, 160], dtype=np.uint8),
    ]:
        with torch.inference_mode():
            logits = head(backbone(reference_transform(rgb)))
            probabilities = logits.softmax(1)[0].tolist()
        result = model.predict(rgb)
        assert result == model.predict(rgb)
        assert result.label == inference.CLASSES[logits.argmax(1).item()]
        assert result.score_bleached == pytest.approx(probabilities[0], abs=1e-7)
        assert result.score_healthy == pytest.approx(probabilities[1], abs=1e-7)
