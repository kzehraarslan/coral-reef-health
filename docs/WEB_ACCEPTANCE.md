# Production workspace acceptance

The TASK 12 implementation is isolated on `feature/aquaenhance-web`, based on
`8bdcf94e5c9c0f0a0121905309d43d23e462b06c`. The approved Ocean Signature
prototype and legacy Gradio implementation remain reference artifacts.

Acceptance requires actual execution, rather than source existence:

- All 208 legacy Python and seven JavaScript checks retain their assertions.
- PNG/JPEG API preparation and enhancement preserve oriented RGB8 resolution.
- Frozen direct-gamma default and WB 0.25 outputs have zero pixel difference.
- Corrupt, unsupported, oversized and non-finite requests are intentionally rejected.
- Admission, timeout, cancellation and temporary-resource cleanup are exercised.
- New frontend state tests reject stale completion/failure after replacement,
  parameter changes, reset and clear; intentional cancellation is not an error.
- Type checking, lint, frontend tests, production build and diff checks pass.
- Real browser upload, processing, slider, reset, replacement and download work.
- Desktop/mobile screenshots and actual image-element measurements are recorded
  with browser engine, CSS viewport and DPR. Chromium does not establish Safari
  compatibility.
- Original main, foundation and prior UI worktree files/status/HEAD/index match
  the preflight preservation manifest. Core scientific source remains byte-identical.

No scientific image-quality or classification claim follows from software
regression checks. The reported loss of fine coral texture remains an unresolved
research concern for a later controlled enhancement-method evaluation.
