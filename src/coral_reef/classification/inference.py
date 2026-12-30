"""Exact frozen MIXED seed-42 EfficientNet-B3 inference (not a diagnosis).

The model is intentionally operator-provided and excluded from Git.
No fitting, downloaded weights or user-controlled model paths.
"""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from math import isfinite
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image
from torch import nn
from torchvision import transforms
from torchvision.transforms import InterpolationMode

from coral_reef.preprocessing.pipeline import validate_rgb_image

MODEL_SHA256 = "bfdaac5e81f5e1f747c95e3e1381d1773f79fa40099e4a0c9af7ff682bbe504d"
MODEL_SIZE = 44_925_225
PROTOCOL_SHA256 = "f2e7c2ffa348f0be36176afa2090bdd3e1d33cc788700cbb993c3991f83404d9"
INITIAL_SHA256 = "1e06b36bf857657a99967d11187ba35ad21ce2685d3466241f3db0333e571556"
MODEL_ID = "efficientnet_b3_mixed_seed42_epoch8"
CLASSES = ("bleached", "healthy")
# 'healthy' is the historical binary training label, not general reef health.
_TRANSFORM = transforms.Compose(
    [
        transforms.Resize(
            (224, 224), interpolation=InterpolationMode.BILINEAR, antialias=True
        ),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ]
)


class _Net(nn.Module):
    """Same names, shapes and forward path as notebook 24's Net."""

    def __init__(self, num_classes: int = 2):
        super().__init__()
        self.backbone = timm.create_model(
            "efficientnet_b3", pretrained=False, num_classes=0, global_pool="avg"
        )
        self.classifier = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(self.backbone.num_features, 256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.3),
            nn.Linear(256, num_classes),
        )

    def forward(self, x):
        return self.classifier(self.backbone(x))


def preprocess_rgb(raw: np.ndarray) -> torch.Tensor:
    """Apply the frozen validation transform to normalized original RGB pixels."""
    validate_rgb_image(raw)
    return _TRANSFORM(Image.fromarray(raw)).unsqueeze(0)


@dataclass(frozen=True)
class ClassificationResult:
    model_id: str
    label: str
    score_bleached: float
    score_healthy: float


class FrozenClassifier:
    """CPU/FP32 evaluation only. Construct via load_classifier."""

    def __init__(self, model: nn.Module):
        self._model = model.eval()

    def predict(self, raw: np.ndarray) -> ClassificationResult:
        with torch.inference_mode():
            logits = self._model(preprocess_rgb(raw))
            if logits.shape != (1, 2) or not torch.isfinite(logits).all():
                raise ValueError("Invalid classifier logits.")
            label = CLASSES[int(logits.argmax(dim=1).item())]
            a, b = logits.softmax(dim=1)[0].tolist()
        if not (isfinite(a) and isfinite(b) and 0 <= a <= 1 and 0 <= b <= 1):
            raise ValueError("Invalid classifier scores.")
        return ClassificationResult(MODEL_ID, label, a, b)


def load_classifier(path: Path | str) -> FrozenClassifier:
    """Load only the byte-identical recorded checkpoint with weights-only loading."""
    with Path(path).open("rb") as stream:
        raw = stream.read(MODEL_SIZE + 1)
    if len(raw) != MODEL_SIZE or sha256(raw).hexdigest() != MODEL_SHA256:
        raise ValueError("Classifier checkpoint integrity check failed.")

    # Load from the verified bytes, not a second open of the path.
    state = torch.load(BytesIO(raw), map_location="cpu", weights_only=True)
    if (
        type(state) is not dict
        or set(state)
        != {"model", "method", "epoch", "protocol_sha256", "initial_sha256"}
        or state["method"] != "MIXED"
        or type(state["epoch"]) is not int
        or state["epoch"] != 8
        or state["protocol_sha256"] != PROTOCOL_SHA256
        or state["initial_sha256"] != INITIAL_SHA256
        or not isinstance(state["model"], dict)
    ):
        raise ValueError("Classifier checkpoint metadata mismatch.")
    if not all(
        isinstance(t, torch.Tensor) and torch.isfinite(t).all().item()
        for t in state["model"].values()
    ):
        raise ValueError("Classifier checkpoint contains invalid tensors.")
    model = _Net().cpu().float()
    model.load_state_dict(state["model"], strict=True)
    return FrozenClassifier(model)
