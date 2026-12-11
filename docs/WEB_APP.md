# AquaEnhance web application

The custom web workspace implements the accepted Ocean Signature design using
React/TypeScript and Vite. FastAPI is a local HTTP adapter around the unchanged
`coral_reef.preprocessing` package. The legacy Gradio app and standalone design
prototype remain separate; no prerecorded enhanced image is shipped by the new
web application.

## Layout

- `apps/web/src`: presentation, request client, explicit state reducer and a small
  React orchestration hook. No scientific processing is implemented in JavaScript.
- `apps/web/public/assets`: verified ocean background, favicon and original sample.
- `src/coral_reef/api`: HTTP contracts, decode normalization and bounded disposable
  worker lifecycle. It calls the existing preprocessing implementation.
- `tests/test_api.py`, `tests/web`: API and frontend behavior checks.
- `docs/WEB_ACCEPTANCE.md`: acceptance criteria; `docs/API.md`: HTTP contract.

Each upload is first prepared by the backend, so the displayed original is the
same oriented, opaque RGB8 input passed to enhancement. PNG alpha is composited
on white; EXIF orientation is applied. ICC profiles are not calibrated. Animated
and 16-bit PNG are intentionally rejected. Scientific processing remains:

bilateral (9, 75/75) → partial Gray World WB (default 0.5) → direct gamma 0.85
→ LAB-L CLAHE (2, 8×8). Display resizing never resamples the processing input or
export. The observed loss of coral texture/detail remains an unresolved research
concern, not a result of a controlled quality study.

## Isolated environments

Use Python 3.12 and Node 24. The maintainer approved the exact dependency
installation on 2026-12-09. `.venv-web` now contains pip 26.2.2 plus the 57
hash-pinned Python wheels. `apps/web/node_modules` contains 29 applicable packages
from the npm lock (83 entries including other platforms). No global installation
or original environment modification was required.

See [approved exact versions and install scope](DEPENDENCIES.md). To reproduce
this machine's Python environment, create an isolated venv, seed its bundled pip,
and use the hash-locked macOS arm64 / Python 3.12 requirements with `--no-deps`
and `--only-binary=:all:`. Then run `pip check`. For the web app, use `npm ci
--ignore-scripts --no-audit --no-fund` in `apps/web`; do not use an unpinned install.
Any new installation still requires maintainer authorization under AGENTS.md.

Core/dev tests can run without Gradio; full legacy validation requires the demo
extra as well. API checks require the API extra and the dev test client. The local
commands use `PYTHONPATH=src`, and tests verify imports resolve to this worktree.

## Local development

From this worktree (the approved dependencies and build are already present):

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" .venv-web/bin/python -B -m uvicorn coral_reef.api.app:app --host 127.0.0.1 --port 8000 --workers 1 --limit-concurrency 8 --timeout-keep-alive 5 --no-access-log
```

In `apps/web`, use the project's `dev` script. Vite binds to 127.0.0.1:5173 and
proxies `/api` to 127.0.0.1:8000. It refuses to silently change ports. Do not pass
`--host 0.0.0.0`, enable public tunnels or add CORS wildcards.

For a local production-build check, use the web `build` script first, stop Vite,
and open `http://127.0.0.1:8000`. FastAPI serves only `/`, the built `/assets`
directory and defined API endpoints. The HTML receives a restrictive same-origin
CSP. These commands are local validation instructions, not deployment approval.

## Validation

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" .venv-web/bin/python -B -m pytest -q -rs -p no:cacheprovider tests
.venv-web/bin/python -B -m ruff check --no-cache src apps/demo/app.py tests
node --test tests/test_workspace_drag.cjs
node --test tests/web/*.test.ts
```

In `apps/web`, run `npm run typecheck`, `npm run lint`, `npm test` and
`npm run build`. For this machine's existing bundled runtime, prepend
`/Users/zehraarslan/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin`
to PATH before invoking the existing npm command; Node 18 is not supported by this
locked Vite version. No Node/global npm installation was performed.
CSS is grouped by independent components and responsive states. Biome’s
`noDescendingSpecificity` heuristic is disabled only for this stylesheet because
it flags unrelated component element selectors. Browser cascade/layout checks
remain required. Reduced-motion overrides use documented, intentional
`!important` declarations.

The new pure TypeScript tests run on Node 24's native type stripping, without a
separate test framework. Browser inspection must exercise the actual API, not a
mock. Record engine, viewport in CSS pixels, DPR and actual image element bounds.
A Chromium result does not establish Safari compatibility.

## State and comparison

Every mutation aborts the old request and advances its identity. The reducer
rejects stale success and failure actions. The hook also guards blob creation
and cleanup. Synchronous event state prevents rapid slider/Enter events from
submitting the previous render's WB strength. Reset clears the current result;
export is available only after processing the current input/parameters.

The side-by-side and slider views display the same actual source/result pair.
Native dialogs provide large viewing and Escape dismissal. The optional neutral
surround changes presentation only. No histogram, classifier or quality metric
is shown without a real implementation and validated interpretation.

## Release boundaries

This is local-only development. It is not a public-service deployment with
authentication, TLS termination, production monitoring or a completed threat
assessment. The single worker and byte/pixel/time limits constrain work, but do
not constitute a strict operating-system RAM quota. A hard process/OS crash can
leave an OS temporary directory; normal completion, rejection, timeout and task
cancellation clean it. Do not claim unconditional storage/privacy guarantees.

Scientific quality, external generalization and classification improvement have
not been demonstrated by software regression tests. Existing research evidence
and historical experiments remain untouched.

See [actual TASK 12 validation](VALIDATION.md) and the
[Safari diagnostic procedure](SAFARI_VALIDATION.md).
