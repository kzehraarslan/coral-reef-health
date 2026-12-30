# BHD three-class checkpoint recovery and validation replay

## Scope
The original BHD three-class task (bleached, dead, healthy) is being
recovered as a separate research mode, not as a replacement for the
MIXED BHD/NOAA binary classifier. The live deployment remains unchanged.

## Frozen candidate
- EfficientNet-B3, RAW, seed 42, epoch 6, selected for recovery before the
  new replay (no selection by the historical test scores).
- SHA-256: `2d7d018a37f4abb48fd126e4e8058010de45dc0f1dcd5206f4081556d072988d`.
- Checkpoint class order from notebook 15B: bleached, dead, healthy.
- The user confirmed the exact digest in Colab on 2026-12-31.
- The checkpoint remains private and is not committed.

## User-executed validation replay (2026-12-31)
The user reported a complete CPU replay of the frozen 229-image BHD
validation cohort. The supplied replay code checked the checkpoint,
cohort and archived validation predictions hashes, image SHA-256 values,
and ordering/label/group agreement before computing metrics.

| Metric | Result |
| --- | ---: |
| Accuracy | 98.69% |
| Balanced accuracy | 99.02% |
| Macro F1 | 97.46% |
| Agreement with archived predicted labels | 100% |
| Maximum absolute score difference | 2.086162567138672e-06 |

| Class | Support | Recall (reported, rounded) |
| --- | ---: | ---: |
| Bleached | 100 | 0.98 |
| Dead | 23 | 1.00 |
| Healthy | 106 | 0.99 |

These are user-reported replay results, not independently rerun in the
repository execution environment. They are historical validation
metrics (not an independent test). The small dead-class cohort and
previous cross-domain transfer degradation limit generalization.
No new training or test access was performed. The predictions remain
uncalibrated; neither classifier is a biological diagnosis tool.

## Local integration
The separate BHD mode is the default in the local UI; the binary mode remains
selectable. Both use original pixels and display model scores separately. The
BHD checkpoint is configured via `AQUAENHANCE_BHD_MODEL_PATH`; retain the
existing binary and RF environment variables. The API rejects nonmatching
checkpoints before deserialization. Use `bhd_three_class_model.pt` as a
separate private model file (44,922,047 bytes). Both classifier endpoints
remain disabled on Render; the live deployment is unchanged.

Run the tests with `AQUAENHANCE_TEST_BHD_MODEL_PATH` set to the private
checkpoint. No checkpoint is included in source or delivery ZIP.

The WP7.4 aggregate summary is now included in the strict research inventory
(78 evidence files; 45 notebooks). The source archive requires actual project
sources, not an agent-specific local instructions file that is absent from the
repository. No scientific results were changed.

### Integration verification (2026-12-31)
- Uploaded checkpoint digest and exact byte size matched the frozen record.
- Python regression run: 303 passed, 45 skipped (unavailable private binary/RF
  checkpoints and optional Gradio dependencies). Real BHD checkpoint/reference
  and API tests passed. The archive tests were rerun after removing the absent
  agent-instructions file from required source paths: 30 passed.
- Web: 27 tests passed; Vite production build, TypeScript and Biome checks
  passed. Legacy JavaScript: 7 tests passed.
- Chromium at 1440 and 390 pixels: actual image upload, V1 enhancement, PNG
  download link, three-class real-checkpoint result, mode switch resets the
  previous prediction without discarding enhancement, explicit absent-binary
  model error, no overflow or page errors. V2 and binary real checkpoint tests
  need the operator's existing local artifacts. Mac/Safari smoke test of this
  revision remains pending. This does not resolve the earlier intermittent
  classifier-availability issue.
