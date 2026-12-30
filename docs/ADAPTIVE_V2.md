# Adaptive V2 — WP6.2–WP6.6 release candidate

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
sections cover the local HTTP and web integration. No production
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


## WP6.5 — local web workspace

The existing image workspace now has two explicitly selectable modes:
manual V1 (default, original WB slider retained) and adaptive V2 (fixed
validated settings). V2 displays the actual selected method and estimated
SSIM difference returned by the API; it does not display measured SSIM
or confidence. Missing/malformed metadata or an unavailable model rejects
the result, without silently substituting V1.

Changing mode cancels outstanding work, discards the previous result and
disables download until a new result arrives. Source pixels remain
unchanged, and the previous manual strength is retained when returning to V1.
Both modes support the existing side-by-side comparison, slider and PNG export.

Verification on the development branch:
- Node 24.24.0; exact lockfile installation, TypeScript check, Biome lint
  and Vite production build passed.
- 20 web unit tests passed, including adaptive transport, malformed
  metadata, explicit unavailability and mode-switch invalidation.
- Real local HTTP integration with the private verified artifact confirmed
  unchanged original dimensions. Headless Chromium runs at 1440, 1024
  and 390 px exercised both A05 and M2C using synthetic inputs, mode
  switching, comparison and PNG downloads; downloaded pixels matched
  actual API output. The unconfigured-model browser check returned an
  explicit 503 and allowed manual recovery only after user mode selection.
- Visual inspection at the three tested widths found no horizontal overflow.

These checks are functional verification, not independent image-quality
evaluation. Live deployment, comparison of the deployment branch with
this branch, full repository testing and private artifact distribution
decisions remain pending. The existing public sample images and live site
were not modified in WP6.5.


## WP6.6 — release candidate reconciliation (2026-12-30)

All 216 blobs in the development tree were retrieved and checked against their
Git object hashes. The candidate combines the adaptive feature work with the
existing Render branch; the three live sample images and their attribution
are carried over byte-for-byte, and public 2 MP / 8 MiB limits, exact host/origin
checks and one-worker lifecycle are retained. The academic introduction site
is unchanged.

- 319 Python tests passed, including legacy Gradio, preprocessing, evidence,
  source-delivery, API, Render settings and actual private selector tests.
  Linux/Python 3.12.16 with FastAPI 0.165.2, HTTPX 0.29.0, Uvicorn 0.55.0,
  Pillow 13.0.0, Gradio 6.33.0, NumPy 2.6.0 and OpenCV 4.14.0.94;
  socksio was installed only for the executor's proxy-aware Gradio tests.
- 20 web unit tests, 7 legacy drag tests, TypeScript, Biome, Ruff, dependency
  consistency check and the public-mode production build passed.
- Real local browser verification at 1440 and 390 px: all three existing
  coral samples processed with V1 and V2 at original 227 x 227 resolution,
  with downloaded pixels matching the API output. Mobile tested sample 1.
  No horizontal overflow or browser page errors in these runs.
- Synthetic 2 MP requests exercised both methods within the configured
  public limits: 1.36 s (A05), 0.81 s (M2C) on the local executor;
  peak child-process RSS 235,664 KiB. These are single-run local measurements,
  not Render latency or total service memory estimates.
- The exact verified model JSON is explicitly ignored by Git. The private
  model is not present in the candidate tree. No upload, deployment or
  production branch mutation has been made.

Pending: maintainer approval of operator-only model hosting, secret-file
configuration on Render, and live post-deploy checks. See [RENDER.md](RENDER.md).
