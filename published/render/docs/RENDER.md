# Render deployment

Deploy the `deploy/render` branch as a Python web service from the repository root.

- Python: 3.12.11; Node: 24.22.1.
- Environment: `VITE_PUBLIC_DEMO=1`, `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`.
- Build: `python -m pip install '.[api]' && cd apps/web && npm ci --include=dev && npm run build`
- Start: `PYTHONPATH=src python -m uvicorn coral_reef.api.app:app --host 0.0.0.0 --port $PORT --workers 1 --limit-concurrency 8 --no-access-log`
- Health check: `/api/health`.

Render supplies RENDER_EXTERNAL_HOSTNAME automatically. Only that exact public hostname and its HTTPS origin are added to the local allowlists. The public demo accepts up to 2 MP / 8 MiB, processes one image at a time, and keeps the original V1 algorithm. Local limits remain 12 MP / 40 MiB. Public limits are conservative initial settings; actual latency and memory use must be validated on the deployed instance. Uploaded images are processed in temporary directories and removed by the existing service lifecycle. The demo is public and does not authenticate users; the free instance is intended for occasional demonstration use.
