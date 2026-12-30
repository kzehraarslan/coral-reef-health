# Adaptive V2 core — WP6.2–WP6.3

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
UIEB image-level reproducibility. The full repository regression suite
and HTTP integration are still pending. No API endpoint, frontend,
production deployment or public fitted artifact is introduced here.
