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

python -B -m ruff check --no-cache src apps/demo/app.py tests
```

These commands validate an existing environment; they do not install dependencies.


## AquaEnhance V1 local workspace

AquaEnhance provides side-by-side source and processed previews, actual image
dimensions, explicit processing, adjustable white balance, parameter reset, and
lossless PNG export. Uploading or clearing a source, changing white balance, or
resetting parameters invalidates the previous result and download.

The interface uses Turkish terminology. PNG and JPEG uploads are supported, with
a maximum decoded image size of 12,000,000 pixels. The RGB uint8 processing
contract and existing validation remain unchanged.

The classical pipeline is bilateral filtering (diameter 9, sigma 75/75), partial
Gray World white balance (default strength 0.5), direct-gamma correction (0.85),
and LAB-L CLAHE (clip limit 2, 8 x 8 grid), in that order. This is a software
workspace, not a coral classifier or a physically validated restoration model.
Regression equality does not demonstrate image-quality or classification gains.

### Ocean interface

The approved local ocean environment is preserved. Original and enhanced images
use transparent viewing areas, with balanced visual scaling and no decorative
image filters, opacity changes, rounded-corner cropping, or color overlays.
CSS enlargement is display-only: processing and exported PNG dimensions remain
those of the input. A transparent surround can influence perceived colors;
use a neutral viewer when assessing scientific color accuracy.

Before upload, the interface shows one centered glass upload area; the comparison
panels and processing controls appear after an image is loaded. Labels and
dimensions sit next to their photograph, with native image tools inside the same
group. At a 1440 x 900 viewport, a square preview targets 520 x 520 CSS pixels;
the actual image element is measured during browser validation. This remains
display enlargement, not super-resolution.

Custom HTML components use the documented `--block-padding` variable to remove
framework spacing. The frosted control surface uses selective blur and a lighter
tint; image ancestors remain transparent and unfiltered.

The control surface uses selective glass styling, pill-shaped actions, a native
keyboard-operable white balance input, visible focus, and reduced-motion rules.
The empty upload surface and empty result message reflect actual image state.
No fabricated example result is displayed.

The scenic asset is `apps/demo/assets/ocean-environment-v1.webp` (1586 x 992,
233,376 bytes). Its existing
[provenance and rights record](apps/demo/assets/PROVENANCE.md) is preserved.
The original code-native favicon and wordmark symbol are documented in
[interface asset construction](apps/demo/assets/INTERFACE_ASSETS.md).

The implementation retains Gradio's public components and event APIs.
Documented `container`, `show_label`, HTML presentation, launch CSS/JS, and
favicon options remove default framing. Application-owned IDs and standard
native-element selectors scope the stylesheet; CSS `:has()` reflects whether
an actual preview image exists. Use a current browser with `:has()` and
`backdrop-filter` support for the full visual treatment.

`apps/demo/workspace.js` observes file-drag events for visual feedback and reads
natural source dimensions after image load. It writes a display-only aspect-ratio
variable on the owned workspace so square, landscape, and portrait photo groups
retain matching labels, image bounds, and metadata. It does not intercept upload
handling, manipulate framework state, or change image data. No external fonts,
remote assets, animation libraries, or runtime dependencies were added.
Native Gradio image tooltips may still use framework-provided English text.

Only the background file is added to the launch file allowlist. The favicon
uses Gradio's dedicated favicon route. Missing scenery fails explicitly.
Optional frontend feedback validation uses the existing Node runtime:

```sh
node --check apps/demo/workspace.js
node --test tests/test_workspace_drag.cjs
```

Node is not required to run the Python application; these checks install nothing.

### Launch

From this checkout's root, use Python 3.12 in an existing environment containing
the core and demo dependencies. Explicitly select this checkout's package when
sharing an environment with another worktree:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONPATH="$PWD/src" \
GRADIO_ANALYTICS_ENABLED=False HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
python -B apps/demo/app.py
```

Open http://127.0.0.1:7860 locally. The launcher binds to loopback only, disables
public sharing and analytics, uses local fonts, and does not open a browser
automatically. Stop it with Ctrl+C. No public tunnel or deployment is configured.

PNG downloads use Gradio's temporary cache; source files are not overwritten.
The application configures hourly cleanup of cache entries older than one hour.
Session state is local and is not a persistent image library. A reset restores
white balance to 0.5, retains the source, and requires explicit reprocessing.

Reusable image metadata and PNG encoding live in `src/coral_reef/workspace.py`.
Presentation and Gradio event orchestration stay in `apps/demo/app.py`, with
styles in `apps/demo/workspace.css`. The preprocessing package is independent
of Gradio. Workspace callback tests follow the same optional-demo policy as the
foundation tests; full validation requires both dev and demo dependencies.

## Custom web workspace

The React/TypeScript + FastAPI application is in `apps/web` and
`src/coral_reef/api`. The approved Ocean Signature reference and Gradio workspace
remain available separately. The web frontend uses actual API processing;
prerecorded prototype outputs are not its processing implementation.

See [web architecture and local commands](docs/WEB_APP.md), the
[API contract and bounds](docs/API.md), and [acceptance criteria](docs/WEB_ACCEPTANCE.md).
Dependencies were installed only in the isolated project environments after
scoped approval. See [actual validation and limitations](docs/VALIDATION.md).
