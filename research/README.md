# Research evidence inventory

This directory contains 45 output-stripped historical/development notebooks and
78 selected exported evidence files across 19 reports. The original transfer
archive is retained outside this repository. No notebook is executed by tests,
verification or source packaging.

Run `python -B scripts/verify_bil401.py`. The audit distinguishes 59 files checked
against prior hashes from 19 summaries whose digests were recorded at export or later inventory update.
All 78 hashes establish content integrity only, not independent authenticity,
training replay or full scientific reproducibility.

Notebook 03 defines the 16 B/W/G/C conditions; notebook 04 applies validation.
A00 skips all stages; A15 must equal the repository direct-gamma V1 pipeline.
Later UIEB notebooks introduce CCM, adaptive choice and frozen evaluation.
BHD grouped/replay/transfer, binary BHD–NOAA, Tayrona and architecture studies
have separate protocols and label semantics. The final architecture experiment
uses BHD/NOAA validation and exploratory Tayrona, not a new held-out test.

Full image cohorts, split manifests, per-example predictions, trained RF objects
and neural checkpoints are not shipped. `adaptive_models.json` records RF
settings/features and color matrices, not a complete serialized fitted forest.
Colab/Drive paths in code describe the historical runtime, not local availability.
An original notebook digest in the manifest refers to the private original;
the publication digest refers to the output-stripped copy.

There is no source-independent external test after Tayrona informed development.
Historical tests and different task definitions must not be pooled. Negative
photometric/MixStyle/threshold/SupCon results are retained without success claims.
See the repository README and each exported protocol for sample sizes and limits.
