"""Frozen BHD-only three-class research model, with private verified weights."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from math import isfinite
from pathlib import Path

import numpy as np
import torch
from torch import nn

from coral_reef.classification.inference import _Net, preprocess_rgb

MODEL_SIZE = 44_922_047
MODEL_SHA256 = "2d7d018a37f4abb48fd126e4e8058010de45dc0f1dcd5206f4081556d072988d"
PROTOCOL_SHA256 = "7bdfd4e310e3da6e93eb583d5925bbf5d6c1399f14dda8c5f9ea64aa33782289"
MODEL_ID = "efficientnet_b3_bhd_raw_seed42_epoch6"
CLASSES = ("bleached", "dead", "healthy")


@dataclass(frozen=True)
class BHDResult:
    model_id: str
    label: str
    score_bleached: float
    score_dead: float
    score_healthy: float


class FrozenBHDClassifier:
    def __init__(self, model: nn.Module):
        self._model = model.eval()

    def predict(self, raw: np.ndarray) -> BHDResult:
        with torch.inference_mode():
            logits = self._model(preprocess_rgb(raw))
            if logits.shape != (1, 3) or not torch.isfinite(logits).all():
                raise ValueError("Invalid BHD classifier logits.")
            label = CLASSES[int(logits.argmax(dim=1).item())]
            scores = logits.softmax(dim=1)[0].tolist()
        if not all(isfinite(v) and 0 <= v <= 1 for v in scores):
            raise ValueError("Invalid BHD classifier scores.")
        return BHDResult(MODEL_ID, label, *scores)

    def explain(self, raw: np.ndarray) -> tuple[str, np.ndarray]:
        """Grad-CAM over the final spatial feature tensor, for the predicted class."""
        import cv2

        # Only the head needs differentiation: no backbone graph or parameter updates.
        with torch.no_grad():
            features = self._model.backbone.forward_features(preprocess_rgb(raw))
        with torch.enable_grad():
            features = features.detach().requires_grad_(True)
            logits = self._model.classifier(self._model.backbone.forward_head(features))
            if logits.shape != (1, 3) or not torch.isfinite(logits).all():
                raise ValueError("Invalid BHD classifier logits.")
            target = int(logits.argmax(dim=1).item())
            gradients = torch.autograd.grad(logits[0, target], features)[0]
            cam = (gradients.mean(dim=(2, 3), keepdim=True) * features).sum(dim=1)
            cam = cam.relu().detach()[0].cpu().numpy()
        if not np.isfinite(cam).all() or float(cam.max() - cam.min()) <= 1e-12:
            raise ValueError("No spatially informative positive activation.")
        cam = (cam - cam.min()) / (cam.max() - cam.min())
        height, width = raw.shape[:2]
        scale = min(1.0, 768 / max(height, width))
        size = (max(1, int(width * scale + 0.5)), max(1, int(height * scale + 0.5)))
        base = cv2.resize(raw, size, interpolation=cv2.INTER_AREA)
        heat = cv2.resize(cam, size, interpolation=cv2.INTER_LINEAR).clip(0, 1)
        colors = cv2.cvtColor(
            cv2.applyColorMap(np.uint8(heat * 255), cv2.COLORMAP_JET),
            cv2.COLOR_BGR2RGB,
        )
        overlay = cv2.addWeighted(base, 0.60, colors, 0.40, 0)
        return CLASSES[target], overlay


def load_bhd_classifier(path: Path | str) -> FrozenBHDClassifier:
    with Path(path).open("rb") as stream:
        raw = stream.read(MODEL_SIZE + 1)
    if len(raw) != MODEL_SIZE or sha256(raw).hexdigest() != MODEL_SHA256:
        raise ValueError("BHD classifier checkpoint integrity check failed.")
    state = torch.load(BytesIO(raw), map_location="cpu", weights_only=True)
    if (
        type(state) is not dict
        or set(state) != {"model", "method", "epoch", "protocol_sha256"}
        or state["method"] != "RAW"
        or type(state["epoch"]) is not int
        or state["epoch"] != 6
        or state["protocol_sha256"] != PROTOCOL_SHA256
        or not isinstance(state["model"], dict)
    ):
        raise ValueError("BHD classifier checkpoint metadata mismatch.")
    if not all(
        isinstance(t, torch.Tensor) and torch.isfinite(t).all().item()
        for t in state["model"].values()
    ):
        raise ValueError("BHD classifier checkpoint contains invalid tensors.")
    model = _Net(num_classes=3).cpu().float()
    model.load_state_dict(state["model"], strict=True)
    return FrozenBHDClassifier(model)
