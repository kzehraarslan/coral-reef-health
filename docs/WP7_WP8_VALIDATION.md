# WP7–WP8 local integration and validation

## Status and boundaries

WP7.2 and WP7.3 implement the local API and web panel, using the frozen
original-pixel classifier. The existing V1/V2 enhancement, three sample
images, comparison and PNG export remain unchanged. The classifier is
loaded in the existing bounded, killable processing worker; the client
does not send a model path. Private weights remain outside Git.
The public-demo build hides the classifier and the server explicitly
disables it on Render. No live deployment has been made.

The evaluation is binary; images outside the training label space (dead,
mixed condition, non-coral, novel locations) are not reliably identified.
Scores are uncalibrated. No biological diagnosis or confidence claim.

## WP7.4 — fixed paired evaluation

The primary comparison is the same exact original image versus its V2
output, with the original classifier and preprocessing frozen. V1
(default WB 0.5) is a secondary comparison. Each image appears in all
three conditions, and the classifier is not retrained or tuned.
The script refuses partial cohorts, verifies every original file SHA-256
against the frozen validation predictions, and reports BHD and NOAA
separately: balanced accuracy, macro F1, accuracy, both recalls,
wrong-to-right and right-to-wrong changes, and prediction flips.
Metrics are descriptive per image; source-photo/site independence is not
established, and this historical validation cohort is not an untouched
test set. No new test data should be opened or used for parameter choice.

### Executed smoke experiment (three demo images)

Frozen classifier and adaptive RF, CPU FP32; all results below are from
actual model inference. Each cell shows the *bleached model score* (%),
rounded for display:

| Demo image | Original | V1 | V2 | V2 method |
| --- | ---: | ---: | ---: | --- |
| reef-410.png | 0.0091 | 0.8678 | 0.0142 | A05 |
| reef-430.png | 0.0647 | 0.0569 | 0.0979 | A05 |
| reef-540.png | 0.0013 | 0.0127 | 0.0036 | A05 |

All nine outputs had the historical `healthy` label. No sign of a
classification label change was seen in these three examples; this is not
an accuracy result. The web asset provenance says the images came from
the BHD Bleached folder. Their individual source-label correspondence,
overlap with training and suitability for biological diagnosis have not
been independently established. If the source labels are correct,
these are potential errors even with very high softmax scores. This
motivates caution and domain-level validation rather than claiming
improvement. The sample images are converted PNGs, not the hash-verified
validation originals.

### Full paired validation: completed; reproduction instructions

The 1,684 validation originals were restored and hash-verified in Colab on
2026-12-30. All 5,052 inferences completed; see [paired results](WP7_PAIRED_RESULTS.md)
for the verified aggregate results. Do not substitute the demo images or
reconstruct original predictions from saved scores. Run the following in a private Python 3.12
environment with the optional classifier dependencies installed and both
private models. The local run accepts any directory of the original files:

```sh
python scripts/evaluate_classifier_enhancement.py \
  --classifier /private/final_model.pt \
  --adaptive /private/adaptive_rf_model.json \
  --validation-csv /private/validation_predictions.csv \
  --images /private/validation-originals \
  --output /private/wp7_paired_validation.json
```

For the original Google Drive/Colab workflow, mount Drive and run the
optional recovery helper from the repo. The historical Colab runtime used
Python 3.13; do not install the Python-3.12-only application package there.
Use the source directory on PYTHONPATH and the original notebook environment
with the pinned torch/torchvision/timm versions plus compatible OpenCV:

```sh
PYTHONPATH=src python scripts/prepare_classifier_validation_colab.py \
  --drive /content/drive/MyDrive \
  --output /content/wp7_validation_originals
```

The helper requires the archived BHD/NOAA preparation manifests and
validation prediction CSV; it verifies their hashes, copies only exact
matched originals, and downloads only the frozen NOAA validation
filenames from the archived Hugging Face dataset revision if not cached.
The helper was executed successfully against the archived Drive sources after
correcting the NOAA manifest digest. To reproduce, run the evaluator above with `PYTHONPATH=src` prepended to the
Python command, those originals, and the private checkpoint paths. Keep
per-image reports outside the repository; review only aggregate results
for publication. No fresh training is required.

## WP8 — local system validation

- Unit/API checks: real private checkpoint parity with notebook reference,
  missing/tampered model, invalid inputs, safe errors, Render disabled,
  temporary file cleanup; existing enhancement regression suite preserved.
- Web checks: original blob transport, fail-closed JSON, model-unavailable
  error, state invalidation, existing enhancement and comparison tests.
- Browser checks: Chromium desktop 1440 px and mobile 390 px;
  sample upload → V2 → original-image classifier → existing PNG link →
  changing mode keeps original-based classification → replacing source
  clears classification. No horizontal overflow or browser runtime errors.
- macOS Safari user-assisted local smoke testing exercised both enhancement
  selection paths and the classifier; observations and residual issue below.
  Live deployment was deliberately deferred.
- Full paired scientific validation is complete on the frozen validation cohort.
  The experiment does not support a classification accuracy gain from enhancement
  with the frozen model. System integration is not a claim of field-ready classification.

### macOS Safari — user-assisted smoke test

The local Mac build and server startup were reported successful by the user,
and screenshots supplied on 2026-12-30 show the loopback application.
The exercised functions were:

- Original-image upload, V2 enhancement, side-by-side result and PNG download.
- A05 and M2C selection on different inputs; the latter displayed a positive
  predicted relative SSIM difference (+0.0051741), consistent with the
  intended selector direction.
- Both binary classifier outputs on original images, including examples
  with less extreme scores (healthy 67.37%, bleached 32.63%).
- Image replacement and split-view comparison with the comparison control.
- The latest eight screenshots show successful class outputs without an
  error banner. These are manual functional observations, not a labeled
  accuracy or independent generalization evaluation.

One earlier classifier-unavailable banner was reported, followed by a
successful retry on the same image. The cause was not established from
server logs; the latest screenshots do not reproduce it. Record the
exercised functions as passing the manual smoke check, with an open
intermittent availability issue to investigate if reproduced and before
public classifier deployment. No fix or production reliability guarantee
is claimed. Displayed class scores are uncalibrated and may round to 100%.

## Launch on Mac

From the new local release branch, use an isolated Python 3.12 venv
and Node 24 as before. The following commands assume the two private model
paths have been replaced with their actual locations.

```sh
python3.12 -m venv ~/.venvs/aquaenhance-wp7
source ~/.venvs/aquaenhance-wp7/bin/activate
python -m pip install '.[api,classifier,test]'
(cd apps/web && npx --yes --package=node@24 --package=npm@10.8.2 -c 'npm ci --no-audit --no-fund && npm run build')
export AQUAENHANCE_ADAPTIVE_MODEL_PATH="/private/adaptive_rf_model.json"
export AQUAENHANCE_CLASSIFIER_MODEL_PATH="/private/final_model.pt"
python -m uvicorn coral_reef.api.app:app --host 127.0.0.1 --port 8000 --workers 1 --limit-concurrency 16
```

Open http://127.0.0.1:8000. Do not expose the loopback service to a LAN
or public tunnel. Model load per request favors killable processing and
artifact integrity over latency; public hosting requires a separate
resource/security review.

Local verification results: 338 Python tests passed with both private
model paths supplied, 25 TypeScript web tests passed, 7 legacy JavaScript
interaction tests passed. Production TypeScript/Vite build, Biome lint,
Ruff lint and format checks passed. The first Python run exposed a missing
SOCKS proxy helper in the execution environment; after installing socksio
locally, the complete suite passed. No project dependency was changed for
that environment-specific issue.
