# Adaptive V2 — WP6.2–WP6.4

The isolated preprocessing core reproduces the frozen A05 and M2C
candidates and 18 raw-image features from notebook 09_UIEB_Final_Test.
The existing V1 pipeline is unchanged.

## Operator-controlled local artifact

Recover the privately verified `adaptive_rf_model.json` from the
AquaEnhance_WP6_Verified_RF.zip checkpoint outside the repository.
Do not add the fitted artifact, the training table or evaluation records
to this public repository. Public redistribution has not been established.

The loader requires the exact byte length and SHA-256 of the verified
artifact, validates the model schema and bounded trees, and performs
inference without pickle, joblib or scikit-learn. It fails explicitly if
the artifact is absent or invalid. Its path must be supplied by the
operator, never directly by an upload or API client.

```python
from coral_reef.preprocessing.adaptive_selector import (
    enhance_adaptive,
    load_frozen_selector,
)

selector = load_frozen_selector("/private/operator/path/adaptive_rf_model.json")
# raw_rgb is a nonempty H x W x 3 NumPy uint8 RGB array.
result = enhance_adaptive(raw_rgb, selector)
# result.image, result.method, result.predicted_delta
```

The predicted delta estimates SSIM(M2C) - SSIM(A05), not a measured
quality score or a probability. A positive value selects M2C;
zero or a negative value selects A05. Only the selected candidate runs.
V2 uses the frozen settings; the V1 manual white-balance control cannot
be applied to this predictor without a distinct validation protocol.

## Local verification

- 22 candidate/feature tests and 20 selector tests passed.
- Direct comparison with notebook functions on 10 synthetic RGB inputs:
  zero maximum pixel difference and zero feature-vector difference.
- Actual verified model: 100 development, 134 validation and 133
  historical test predictions replayed with zero numerical difference
  and zero method-selection mismatch.
- Four synthetic RGB inputs exercised both A05 and M2C through the
  full core; source arrays were unchanged and selected outputs matched
  direct candidate execution.
- OpenCV 4.14.0, NumPy 2.3.5; Ruff passed for the added modules and tests.

These checks do not establish new independent test performance or raw
UIEB image-level reproducibility. The full repository regression suite remains pending. The following
section covers the local HTTP integration. No frontend, production
deployment or public fitted artifact is introduced.

## WP6.4 — optional local HTTP integration

Set the operator-controlled environment variable before starting the API:

```sh
export AQUAENHANCE_ADAPTIVE_MODEL_PATH="/absolute/private/path/adaptive_rf_model.json"
uvicorn coral_reef.api.app:app --host 127.0.0.1 --port 8000 --workers 1
```

Keep the recovered JSON outside the public repository. The worker validates
its pinned digest on every adaptive request; an absent, unreadable or altered
artifact results in HTTP 503 (`adaptive_unavailable`), never a substitute
prediction. The private model path is not a request parameter and is not
returned to the client.

```sh
curl --fail-with-body -D adaptive_headers.txt -H 'Content-Type: image/png' \
  --data-binary @example.png 'http://127.0.0.1:8000/api/enhance/adaptive' \
  --output adaptive_result.png
```

The PNG is full-resolution. `X-Enhancement-Method` identifies A05 or M2C;
`X-Predicted-SSIM-Delta` is the estimated difference in SSIM, not an observed
SSIM or confidence score. Both methods share the existing decode and
per-request isolated worker lifecycle, including limits, deadlines and cleanup.
The V1 endpoint, health contract and deployment configuration remain unchanged.
The local API is not a public hosting configuration.

Private integration test (optional artifact, otherwise skipped):
```sh
AQUAENHANCE_TEST_MODEL_PATH="$AQUAENHANCE_ADAPTIVE_MODEL_PATH" \
  pytest -q tests/test_adaptive_api.py
```

WP6.4 verification: 78 targeted tests passed (candidate, selector, existing
API and new adaptive API tests), including the actual private artifact and
V1 regression tests. Executed in the available local environment with
FastAPI 0.141.1, HTTPX 0.28.1, Pillow 13.0.0 and Uvicorn 0.52.1; the
repository's declared API dependency ranges and a full checkout remain
to be verified in the deployment environment.
