# Render deployment

Deploy the `deploy/render` branch as a Python web service from the repository root.

- Python: 3.12.11; Node: 24.22.1.
- Environment: `VITE_PUBLIC_DEMO=1`, `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`.
- Build: `python -m pip install '.[api]' && cd apps/web && npm ci --include=dev && npm run build`
- Start: `PYTHONPATH=src python -m uvicorn coral_reef.api.app:app --host 0.0.0.0 --port $PORT --workers 1 --limit-concurrency 8 --no-access-log`
- Health check: `/api/health`.

Render supplies RENDER_EXTERNAL_HOSTNAME automatically. Only that exact public hostname and its HTTPS origin are added to the local allowlists. The public demo accepts up to 2 MP / 8 MiB and processes one image at a time. V1 retains its original algorithm. Local limits remain 12 MP / 40 MiB. Public limits are conservative initial settings; actual latency and memory use must be validated on the deployed instance. Uploaded images are processed in temporary directories and removed by the existing service lifecycle. The demo is public and does not authenticate users; the free instance is intended for occasional demonstration use.


## WP6 release candidate (not yet deployed)

The release candidate reconciles the adaptive feature branch with the live
Render branch, preserving the existing three sample assets and attribution,
V1 workflow, exact host/origin allowlists and public size limits.
Do not switch the live branch until the maintainer has approved the model
hosting terms, configured the verified artifact and approved the release.

UIEB's [official dataset page](https://li-chongyi.github.io/proj_benchmark.html)
restricts the dataset itself to academic/non-commercial use and prohibits
dataset redistribution. This does not independently resolve the terms for
public serving of the fitted model. No UIEB raw/reference images, per-example
training rows or fitted tree ensemble are added to GitHub. Confirm that the
intended operator-only hosting and academic demo are permitted before proceeding.

If approved, configure the operator-only 216,363-byte verified JSON through
[Render Secret Files](https://render.com/docs/configure-environment-variables#secret-files):

- Secret file name: `adaptive_rf_model.json`. Copy the exact bytes from the
  privately verified checkpoint; do not reformat the JSON or append a newline.
- Environment variable: `AQUAENHANCE_ADAPTIVE_MODEL_PATH=/etc/secrets/adaptive_rf_model.json`.
- Keep it out of the repository, build assets, logs, client code and public
  environment variables. Only the path is configured as a normal env var.
- Preserve V1 settings, public limits, single worker and existing URL.
- Deploy only after configuration and approval. Verify on the live instance
  with a non-sensitive image (V1, V2, selected method, PNG dimensions, health,
  and missing-model behavior on a non-production service). Review memory and
  latency on the actual hosting tier; local timings are not hosting benchmarks.
- Roll back to the prior deploy if health, output, memory or latency regresses.

Absent or unverified model data produces a safe HTTP 503 and never substitutes
the manual algorithm. No secret file is provisioned by this release candidate.
