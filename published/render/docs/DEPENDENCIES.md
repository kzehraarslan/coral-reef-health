# Approved scoped dependency installation

Status: scoped installation approved by the maintainer on 2026-12-09.
The installation and validation outcomes must be recorded separately; approval
does not establish successful execution.

## Scope and network

Only this worktree's `.venv-web`, `apps/web/node_modules` and ignored local package
caches may receive installed packages. The original `.venv`, main repository,
foundation and previous UI worktree remain unchanged. No global packages or Node
upgrade are needed. Existing bundled Node 24.22.3 and npm 10.8.2 are reused.

Python's bundled `ensurepip` seeded pip **26.2.2** offline in `.venv-web`.
The 57 pinned, hash-verified Python wheels below were fetched only from
`pypi.org` / `files.pythonhosted.org`. They total 122,807,699 archive bytes in the
selected metadata. No source builds, pretrained weights or external model assets
are included. Gradio and its dependencies are retained solely to execute the
legacy application regression suite.

The nine exact direct npm packages below and their locked mandatory/platform
compatible dependencies were fetched only from `registry.npmjs.org`.
`npm ci --ignore-scripts --no-audit --no-fund` disables dependency lifecycle
scripts and external audit/funding calls. The lock includes optional packages for
other platforms; npm installs only the applicable platform variants.

No other external services, installations, public servers or deployments are
authorized by this proposal. Registry metadata resolution created the lockfile;
`node_modules` was verified absent afterward.

## Direct frontend packages

| Package | Proposed version | Purpose |
| --- | --- | --- |
| `react` | `19.3.1` | UI state and components |
| `react-dom` | `19.3.1` | Browser rendering |
| `@biomejs/biome` | `2.6.10` | Frontend lint without a plugin stack |
| `@types/node` | `24.19.4` | Node 24 configuration/test type declarations |
| `@types/react` | `19.3.3` | React type declarations |
| `@types/react-dom` | `19.3.0` | DOM integration type declarations |
| `@vitejs/plugin-react` | `6.3.1` | React/Vite integration |
| `typescript` | `7.0.2` | Static type validation |
| `vite` | `8.4.2` | Local development and production build |

## Direct Python packages

| Package | Proposed version | Purpose |
| --- | --- | --- |
| fastapi | 0.165.1 | Thin local HTTP API |
| uvicorn | 0.55.0 | Loopback ASGI server |
| pillow | 13.0.0 | Verified decode, orientation and RGB8 normalization |
| numpy | 2.5.5 | Existing scientific engine, matched to baseline |
| opencv-python-headless | 4.14.0.94 | Existing scientific engine, matched to baseline |
| pytest | 9.2.0 | Python regression and API tests |
| ruff | 0.17.6 | Python lint |
| httpx | 0.29.0 | API test client |
| gradio | 6.33.0 | Preserved legacy tests only |

No multipart parser is required by the new raw-body API. `python-multipart`
remains a transitive Gradio requirement for legacy validation.

## Full Python environment

The machine-specific lock is
[`requirements-web-macos-arm64-py312.lock`](../requirements-web-macos-arm64-py312.lock).
It pins every required wheel and its SHA-256 for macOS arm64 / Python 3.12.
This is intentionally not presented as a cross-platform lock.

| Package | Version |
| --- | --- |
| `annotated-doc` | `0.0.7` |
| `annotated-types` | `0.8.0` |
| `anyio` | `4.16.0` |
| `brotli` | `1.2.1` |
| `certifi` | `2026.11.20` |
| `click` | `8.5.1` |
| `fastapi` | `0.165.1` |
| `filelock` | `4.3.2` |
| `fsspec` | `2026.9.0` |
| `gradio` | `6.33.0` |
| `gradio-client` | `2.7.2` |
| `groovy` | `0.1.2` |
| `h11` | `0.16.0` |
| `hf-gradio` | `0.4.1` |
| `hf-xet` | `1.8.0` |
| `httpcore` | `1.0.9` |
| `httpcore2` | `2.17.1` |
| `httpx` | `0.29.0` |
| `httpx2` | `2.17.1` |
| `huggingface-hub` | `2.5.0` |
| `idna` | `3.20` |
| `iniconfig` | `2.3.1` |
| `jinja2` | `3.1.6` |
| `markdown-it-py` | `4.3.0` |
| `markupsafe` | `3.0.4` |
| `mdurl` | `0.1.2` |
| `numpy` | `2.5.5` |
| `opencv-python-headless` | `4.14.0.94` |
| `opentelemetry-api` | `1.45.3` |
| `orjson` | `3.13.0` |
| `packaging` | `26.4` |
| `pandas` | `3.1.2` |
| `pillow` | `13.0.0` |
| `pluggy` | `1.7.0` |
| `pydantic` | `2.14.4` |
| `pydantic-core` | `2.50.5` |
| `pydub` | `0.25.1` |
| `pygments` | `2.21.0` |
| `pytest` | `9.2.0` |
| `python-dateutil` | `4.0.0` |
| `python-multipart` | `0.0.34` |
| `pytz` | `2026.6` |
| `pyyaml` | `6.0.4` |
| `rich` | `15.0.0` |
| `ruff` | `0.17.6` |
| `safehttpx` | `0.1.7` |
| `semantic-version` | `2.10.0` |
| `shellingham` | `1.5.4` |
| `starlette` | `1.10.0` |
| `tomlkit` | `0.14.0` |
| `tqdm` | `4.70.1` |
| `truststore` | `0.10.5` |
| `typer` | `0.29.3` |
| `typing-extensions` | `4.16.0` |
| `typing-inspection` | `0.4.5` |
| `tzdata` | `2026.6` |
| `uvicorn` | `0.55.0` |

## Resolved npm inventory

[`apps/web/package-lock.json`](../apps/web/package-lock.json) records exact
versions, tarball locations and integrity hashes. The following 83 entries
include platform-optional variants; they are not 83 installed runtime packages.

| Package | Version | Optional |
| --- | --- | --- |
| `@biomejs/biome` | `2.6.10` | no |
| `@biomejs/cli-android-arm64` | `2.6.10` | yes |
| `@biomejs/cli-android-x64` | `2.6.10` | yes |
| `@biomejs/cli-darwin-arm64` | `2.6.10` | yes |
| `@biomejs/cli-darwin-x64` | `2.6.10` | yes |
| `@biomejs/cli-linux-arm64` | `2.6.10` | yes |
| `@biomejs/cli-linux-arm64-musl` | `2.6.10` | yes |
| `@biomejs/cli-linux-x64` | `2.6.10` | yes |
| `@biomejs/cli-linux-x64-musl` | `2.6.10` | yes |
| `@biomejs/cli-win32-arm64` | `2.6.10` | yes |
| `@biomejs/cli-win32-x64` | `2.6.10` | yes |
| `@oxc-project/types` | `0.161.0` | no |
| `@rolldown/binding-android-arm-eabi` | `1.4.0` | yes |
| `@rolldown/binding-android-arm64` | `1.4.0` | yes |
| `@rolldown/binding-darwin-arm64` | `1.4.0` | yes |
| `@rolldown/binding-darwin-x64` | `1.4.0` | yes |
| `@rolldown/binding-freebsd-x64` | `1.4.0` | yes |
| `@rolldown/binding-linux-arm-gnueabihf` | `1.4.0` | yes |
| `@rolldown/binding-linux-arm64-gnu` | `1.4.0` | yes |
| `@rolldown/binding-linux-arm64-musl` | `1.4.0` | yes |
| `@rolldown/binding-linux-ppc64-gnu` | `1.4.0` | yes |
| `@rolldown/binding-linux-s390x-gnu` | `1.4.0` | yes |
| `@rolldown/binding-linux-x64-gnu` | `1.4.0` | yes |
| `@rolldown/binding-linux-x64-musl` | `1.4.0` | yes |
| `@rolldown/binding-openharmony-arm64` | `1.4.0` | yes |
| `@rolldown/binding-wasm32-wasi` | `1.4.0` | yes |
| `@rolldown/binding-win32-arm64-msvc` | `1.4.0` | yes |
| `@rolldown/binding-win32-x64-msvc` | `1.4.0` | yes |
| `@rolldown/pluginutils` | `1.1.2` | no |
| `@types/node` | `24.19.4` | no |
| `@types/react` | `19.3.3` | no |
| `@types/react-dom` | `19.3.0` | no |
| `@typescript/typescript-aix-ppc64` | `7.0.2` | yes |
| `@typescript/typescript-darwin-arm64` | `7.0.2` | yes |
| `@typescript/typescript-darwin-x64` | `7.0.2` | yes |
| `@typescript/typescript-freebsd-arm64` | `7.0.2` | yes |
| `@typescript/typescript-freebsd-x64` | `7.0.2` | yes |
| `@typescript/typescript-linux-arm` | `7.0.2` | yes |
| `@typescript/typescript-linux-arm64` | `7.0.2` | yes |
| `@typescript/typescript-linux-loong64` | `7.0.2` | yes |
| `@typescript/typescript-linux-mips64el` | `7.0.2` | yes |
| `@typescript/typescript-linux-ppc64` | `7.0.2` | yes |
| `@typescript/typescript-linux-riscv64` | `7.0.2` | yes |
| `@typescript/typescript-linux-s390x` | `7.0.2` | yes |
| `@typescript/typescript-linux-x64` | `7.0.2` | yes |
| `@typescript/typescript-netbsd-arm64` | `7.0.2` | yes |
| `@typescript/typescript-netbsd-x64` | `7.0.2` | yes |
| `@typescript/typescript-openbsd-arm64` | `7.0.2` | yes |
| `@typescript/typescript-openbsd-x64` | `7.0.2` | yes |
| `@typescript/typescript-sunos-x64` | `7.0.2` | yes |
| `@typescript/typescript-win32-arm64` | `7.0.2` | yes |
| `@typescript/typescript-win32-x64` | `7.0.2` | yes |
| `@vitejs/plugin-react` | `6.3.1` | no |
| `csstype` | `3.2.4` | no |
| `detect-libc` | `2.1.2` | no |
| `fdir` | `6.5.0` | no |
| `fsevents` | `2.3.3` | yes |
| `lightningcss` | `1.33.0` | no |
| `lightningcss-android-arm64` | `1.33.0` | yes |
| `lightningcss-darwin-arm64` | `1.33.0` | yes |
| `lightningcss-darwin-x64` | `1.33.0` | yes |
| `lightningcss-freebsd-x64` | `1.33.0` | yes |
| `lightningcss-linux-arm-gnueabihf` | `1.33.0` | yes |
| `lightningcss-linux-arm64-gnu` | `1.33.0` | yes |
| `lightningcss-linux-arm64-musl` | `1.33.0` | yes |
| `lightningcss-linux-x64-gnu` | `1.33.0` | yes |
| `lightningcss-linux-x64-musl` | `1.33.0` | yes |
| `lightningcss-win32-arm64-msvc` | `1.33.0` | yes |
| `lightningcss-win32-x64-msvc` | `1.33.0` | yes |
| `nanoid` | `3.3.20` | no |
| `napi-windows-process-start-time` | `0.1.0` | yes |
| `picocolors` | `1.1.1` | no |
| `picomatch` | `4.0.7` | no |
| `postcss` | `8.5.34` | no |
| `react` | `19.3.1` | no |
| `react-dom` | `19.3.1` | no |
| `rolldown` | `1.4.0` | no |
| `scheduler` | `0.28.0` | no |
| `source-map-js` | `1.3.0` | no |
| `tinyglobby` | `0.2.17` | no |
| `typescript` | `7.0.2` | no |
| `undici-types` | `7.24.6` | no |
| `vite` | `8.4.2` | no |

## Approved installation and verification commands

From this worktree only:

```sh
.venv-web/bin/python -B -m ensurepip --default-pip
.venv-web/bin/python -B -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: --require-hashes --no-deps --no-compile --cache-dir artifacts/qa/task12/pip-cache -r requirements-web-macos-arm64-py312.lock
.venv-web/bin/python -B -m pip check
```

The requirements list contains the entire verified dependency closure; `--no-deps`
prevents silently resolving additional packages. `pip check` must validate that
closure. Any missing dependency or unavailable pinned wheel is a stop condition,
not permission to change versions automatically.

Run npm with the existing Node 24 runtime, empty task-local npm configuration,
cache inside `artifacts/qa/task12`, and the lockfile via `npm ci --ignore-scripts
--no-audit --no-fund`. Verify the lockfile is unchanged, report the actual installed
inventory, then run all test/lint/typecheck/build and browser validation.

Actual outcome: 57 wheels plus pip installed in `.venv-web`; `pip check` reported
no broken requirements. npm installed 29 applicable packages; no lifecycle
scripts, global packages or external audit calls were run.
