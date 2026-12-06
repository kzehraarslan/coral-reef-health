# Coral Reef Health Analysis

A research-oriented computer vision project focused on underwater
image enhancement and coral reef analysis using classical machine
learning and deep learning techniques.

## Project Objectives

- Develop reproducible underwater image enhancement pipelines.
- Investigate linear algebra and classical machine learning methods.
- Evaluate CNN and CNN-Transformer classification architectures.
- Analyze the impact of preprocessing on model performance.
- Build a web application for underwater image enhancement.
- Support scientific research through reproducible experiments.

## Datasets

### BHD Corals
Used for coral health classification:
- Healthy
- Bleached
- Dead

### ReefNet RSG
Used for benthic and reef substrate classification.

Note: ReefNet's original labels are not directly equivalent to
Healthy, Bleached, and Dead health categories.

## Repository Structure

- `src/coral_reef/` - Core image processing and machine learning code
- `apps/` - Web application
- `configs/` - Experiment configurations
- `scripts/` - Reproducible execution scripts
- `tests/` - Automated tests
- `notebooks/` - Research notebooks
- `docs/` - Technical documentation
- `paper/` - Scientific manuscript and supporting materials

## Current Status

The repository is undergoing reconstruction and consolidation
of previous research experiments.

Existing experimental results and checkpoints will be audited
before being integrated into the new codebase.

## Research Integrity

Experimental results must be traceable to their datasets,
configurations, model checkpoints, and evaluation procedures.

Large datasets, model weights, and credentials are not stored
directly in this Git repository.

## Development

Project structure and reproducibility infrastructure are
currently being established.

### Validation environments

Use Python 3.12 and an already configured environment:

- Core validation requires the package's core dependencies and `dev` extra
  (`.[dev]`). Demo-specific tests explicitly skip if Gradio is unavailable.
- Full validation requires both `dev` and `demo` extras (`.[dev,demo]`).
  Gradio must be available so all callback tests run.
- Only a missing Gradio package permits a skip. Unexpected import failures in an
  installed Gradio package or its dependencies remain test errors.

Run from the repository root; `-rs` reports every skip reason:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
GRADIO_ANALYTICS_ENABLED=False HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
python -B -m pytest -q -rs -p no:cacheprovider tests

python -B -m ruff check --no-cache src/coral_reef/preprocessing/pipeline.py apps/demo/app.py tests
```

These commands validate an existing environment; they do not install dependencies.
