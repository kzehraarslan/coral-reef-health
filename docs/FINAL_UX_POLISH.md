# AquaEnhance — Final interface review

## Scope

This revision changes the web interface, not preprocessing, model weights,
class mappings, classification decision rules or the adaptive selection rule.
The public deployment is outside its scope.

- Preserve the ocean theme while improving panel contrast, hierarchy, spacing
  and small-screen layout.
- Use user-facing labels for enhancement and classification. Keep method codes,
  estimated SSIM differences, model names and experimental parameters in the
  method dialog's technical disclosure.
- Clarify that classification uses the original input, requires a coral image,
  does not verify coral presence, and is a research prediction rather than a
  biological diagnosis. Keep uncalibrated model-score qualifications visible;
  avoid displaying extreme rounded scores as exactly zero or one hundred percent.
- Prevent conflicting enhancement and classification actions while processing;
  retain actionable errors, retry behavior and accessible labels.

## Verification

- Web unit tests: 29 passed.
- Biome lint, TypeScript check, production bundle and git diff check: passed.
- Chromium browser smoke checks at 1440, 390 and 320 CSS pixels: upload, manual
  enhancement, download-link availability, image comparison, neutral background,
  adaptive UI response handling (mocked), technical disclosure and horizontal
  overflow checks passed.
- Real restored BHD three-class checkpoint exercised at desktop and 390-pixel
  widths. The binary classifier and adaptive RF checkpoints were not available
  for this review; their real inference was not revalidated.
- No independent classification accuracy evaluation was performed in this UI
  review. The existing scientific limitations and validation records remain
  applicable.

Before public release: perform the final Safari/macOS and mobile-device checks
with all verified checkpoints and review hosting availability and request limits.
