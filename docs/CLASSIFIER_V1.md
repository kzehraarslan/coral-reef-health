# WP7.1 — Frozen binary coral classifier

This is an optional, local-only inference prototype. WP7.2–7.3 add a
separate classifier endpoint and panel to the existing enhancement workflow;
Render deployment remains unchanged. It uses **original
RGB pixels**, never the enhanced output by default.

## Frozen model and scope

- EfficientNet-B3, MIXED BHD/NOAA training, original pilot (seed 42,
  fixed epoch 8). This is the original pilot checkpoint, not a selection
  of the best of the later seeds.
- Class order: `bleached`, `healthy`. The latter is the historical dataset
  label, not a diagnosis of overall coral or reef health; dead coral and
  other conditions are outside the binary scope.
- Inference: CPU FP32, eval mode, 224×224 PIL bilinear resizing,
  ToTensor and ImageNet normalization (same as notebook 24).
- Softmax outputs are uncalibrated model scores, not guaranteed
  probabilities of biological health. Real deployment requires further
  independent evaluation and domain-shift assessment.
- Enhancement benefit for classification has not been demonstrated.
  A paired original/enhanced evaluation is a separate research task.

## Artifact custody and verification

Keep the operator-provided `final_model.pt` outside the repository.
The checkpoint is 44,925,225 bytes, SHA-256
`bfdaac5e81f5e1f747c95e3e1381d1773f79fa40099e4a0c9af7ff682bbe504d`.
This matches the archived binary test protocol and training completion
record. The supplied validation CSV hash also matches its training record.
The loader enforces the exact checkpoint size and SHA-256 before
weights-only CPU deserialization, verifies metadata, and strictly loads
the model state. No network access or fallback weights are used.

The 1,684 saved validation predictions were checked for unique IDs,
expected class order, score consistency, and agreement with the training
record. Recalculated metrics:

| Source | N | Accuracy | Balanced accuracy | Macro F1 |
| --- | ---: | ---: | ---: | ---: |
| BHD | 194 | 100.00% | 100.00% | 100.00% |
| NOAA | 1,490 | 88.32% | 86.71% | 87.26% |

These are historical **validation**, not independent test metrics. The
validation images were not supplied with the checkpoint, so these
metrics are a replay of saved predictions, not fresh image inference.
Tayrona was used to inform subsequent development and is not an untouched
final test. The three web sample images were smoke-tested for inference,
not used to estimate model accuracy.

## Local operator setup

Use Python 3.12 in an isolated environment. On macOS:

```sh
python -m pip install '.[classifier,test]'
```

On Linux CPU-only, install the CPU PyTorch wheels first:

```sh
python -m pip install torch==2.14.1 torchvision==0.29.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install '.[classifier,test]'
```

To run the optional tests against the private checkpoint:

```sh
AQUAENHANCE_TEST_CLASSIFIER_PATH=/absolute/path/final_model.pt \
OMP_NUM_THREADS=1 pytest -q tests/test_classification_inference.py
```

Without the checkpoint, the private artifact test is skipped. Without the
optional classifier libraries, the classifier tests are skipped; standard
enhancement installation does not require PyTorch.

Programmatic inference accepts an RGB uint8 NumPy array:

```python
from PIL import Image
import numpy as np
from coral_reef.classification.inference import load_classifier

classifier = load_classifier("/absolute/path/final_model.pt")
result = classifier.predict(np.array(Image.open("input.png").convert("RGB")))
print(result)
```

Verified on Linux CPU using torch 2.14.1+cpu, torchvision 0.29.1+cpu,
and timm 1.0.31: 11 classifier tests passed, including strict checkpoint
loading, preprocessing parity, and score parity against a separately
constructed notebook-reference model on two deterministic input arrays.
Three repository sample images also produced finite inference scores.
This does not verify inference parity against the historic CUDA runtime
on validation images. macOS classifier execution remains to be verified. See the WP7 implementation
and validation record in [WP7_WP8_VALIDATION.md](WP7_WP8_VALIDATION.md).
