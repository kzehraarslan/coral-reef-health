# BIL401 local validation — 2026-12-15

Base: f05e87ed5223df30332dbaf9068c6bf911acca1a; branch: chore/bil401-submission.
No scientific experiments were run for this delivery.

## Actual automated validation

Existing approved Python 3.12 environment, read-only; PYTHONDONTWRITEBYTECODE=1,
-B, PYTHONPATH=$PWD/src and offline Gradio/HF settings. No installation.

| Command | Actual result |
| --- | --- |
| python -B -m pytest -q -rs -p no:cacheprovider tests | **269 passed**, 15.16 s, no skips |
| python -B -m ruff check --no-cache . | Passed |
| python -B scripts/verify_bil401.py | 45 notebooks / 77 evidence files passed |
| node --test tests/test_workspace_drag.cjs | 7 passed |
| npm test (apps/web) | 15 passed |
| npm run lint, npm run typecheck, npm run build | Passed |
| node --check site/site.js; node --check site/site-config.js | Passed |
| git diff --check | Passed |

30 delivery tests cover evidence tampering, notebook output rejection, all eight
report work-package names/dates, static anchors/assets, public allowlisting,
forbidden paths, private-content patterns, clean-commit binding, overwrite/dirty
state rejection, symlinks, incomplete ZIPs and Git export-ignore/export-subst.
Disposable Git repositories used by tests are fixtures, not project history.

Historical notebooks initially produced 607 Ruff findings, mainly imports and
alternative definitions. Their audited source was preserved. They are explicitly
excluded from application lint and verified as immutable stripped research
records. This does not certify execution in the present web environment.

## Numerical and browser validation

V1 pipeline bytes match the base commit. Frozen default and WB 0.25 comparisons
both have maximum pixel difference **0**. Package imports resolve to this checkout.
The browser-downloaded WB 0.25 PNG matches frozen pixels at **32 × 24** resolution.

Chromium-based in-app browser: file-chooser upload, WB 0.25 immediately followed
by Enter, processing, actual PNG download, neutral slider comparison, reset
(invalidating result/download), clear and synthetic example processing succeeded.
In the measured workspace, slider photographs shared 388 × 291 CSS-pixel bounds
and 16-pixel neutral gutters. No console errors/warnings were observed.
Native OS drag-and-drop and Safari/WebKit were not independently verified here.

The separate site was prepared from exactly seven allowlisted files and served
only on loopback. At **320 / 390 / 1440** CSS-pixel viewport widths, document scroll
width matched viewport width; tables scrolled within their containers. Synthetic
images loaded and plan navigation reached all eight work packages. Actual
screenshots are retained only in ignored local QA. Test servers were stopped.

## Independent review

A read-only independent review found an archive gap: checkout verification did
not prove Git archive retained every research member. ZIP contents now match the
complete commit tree and are verified directly with the 45/77 manifests. Three
targeted regressions were added. Historical sample provenance and current Safari
fixture dimensions were clarified. Final reviewer verdict: **APPROVE for local
delivery sources**; 31 independent tests passed.

## Boundaries

Results are exported research records, not independently reproduced experiments.
Raw data, checkpoints and full per-example artifacts remain unavailable. No V2,
remote Issues, push, merge or deployment occurred. Git identity/history is not
rewritten. Public publication remains blocked on access and historical
privacy/asset-rights review (DISTRIBUTION.md). The final ZIP is generated separately
from the clean final local commit.

## CSV byte preservation correction

The first staged diff check flagged CRLF record terminators in the original
exported audit.csv. The initial integration commit was created before stopping
that sequence; no source or evidence data was lost. A follow-up commit defines
research/** as byte-preserved (-text), and treats CR at CSV line endings as valid
without allowing other trailing whitespace. Evidence bytes and all original
hashes remain unchanged. A core.autocrlf=true checkout regression covers this
portability requirement. Both local commits are retained; history is not rewritten.
