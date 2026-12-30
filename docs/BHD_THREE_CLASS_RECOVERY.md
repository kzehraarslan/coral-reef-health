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

## Next
Recover the private checkpoint locally without overwriting the binary
weights; add a separate, explicitly labeled BHD three-class mode,
verify the real model and regression tests, and keep publication deferred.
