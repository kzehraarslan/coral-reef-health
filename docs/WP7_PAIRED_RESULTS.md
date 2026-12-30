# WP7.4 — paired enhancement/classification validation results

Experiment completed 2026-12-30 in Colab on CPU. The frozen MIXED seed-42
EfficientNet-B3 model was applied to each of the same 1,684 original validation
images (BHD 194, NOAA 1,490), their V1 (WB 0.5) and adaptive V2 outputs:
5,052 inferences, no training, no new test access.

## Integrity and reproducibility

The private report SHA-256 is
`8288dbd1c515f747c688a7e7b49191d9ecfdda6c2f0416c49946f609cfc7c658`.
The report's model digests match both verified private artifacts. All 1,684
unique image identifiers, labels, domains and group identifiers match the
archived validation prediction CSV. The raw predictions agree with the
historical validation labels **on all 1,684 predicted labels** (agreement,
not ground-truth accuracy); mean absolute bleached-score difference is
1.40e-7, maximum 3.16e-6. All scores are finite and bounded and sum to one
within 1e-6. Accuracy, balanced accuracy and macro F1 were independently
recomputed from the per-image results and match the report.

The Colab preparation script checked exact file hashes and recovered only
the original validation cohort. The per-image report, weights and raw
dataset are not published; aggregate evidence is in
[summary.json](../research/evidence/wp7_paired_validation/summary.json).

## Metrics (percent)

| Domain | Input | Accuracy | Balanced accuracy | Macro F1 | Bleached recall | Healthy recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| BHD | Original | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 |
| BHD | V1 | 93.30 | 93.36 | 93.28 | 98.96 | 87.76 |
| BHD | V2 | 94.85 | 94.87 | 94.84 | 96.88 | 92.86 |
| NOAA | Original | 88.32 | 86.71 | 87.26 | 80.55 | 92.87 |
| NOAA | V1 | 78.72 | 80.72 | 78.33 | 88.36 | 73.09 |
| NOAA | V2 | 85.30 | 84.20 | 84.22 | 80.00 | 88.40 |

Balanced accuracy changes vs original: BHD V1 -6.64 percentage points,
V2 -5.13 pp; NOAA V1 -5.98 pp, V2 -2.51 pp. V2 exceeds V1 by 1.51 pp
(BHD) and 3.48 pp (NOAA), but neither exceeds the original-input baseline.

## Paired error analysis

| Domain | Comparison | Wrong → right | Right → wrong | Net correct change |
| --- | --- | ---: | ---: | ---: |
| BHD | Original → V1 | 0 | 13 | -13 |
| BHD | Original → V2 | 0 | 10 | -10 |
| NOAA | Original → V1 | 61 | 204 | -143 |
| NOAA | Original → V2 | 31 | 76 | -45 |
| BHD | V1 → V2 | 9 | 6 | +3 |
| NOAA | V1 → V2 | 165 | 67 | +98 |

BHD raw was already correct on all 194 examples, so no further gain was
possible on that cohort. NOAA V1 increased bleached recall from 443/550
to 486/550 at the cost of healthy recall: correctly classified healthy
images fell from 873/940 to 687/940. In other words the number of healthy
images predicted as bleached rose from 67 to 253. V2 reduced these false
positives to 109 (831/940 healthy correct) but had 440/550 bleached correct.
The V2 classifier scores are not calibrated and the shift does not establish
a biological cause. Changes in color/contrast and the input distribution
are plausible mechanisms, not confirmed causal explanations.

## Adaptive selection observations

| Domain | A05 selected | M2C selected |
| --- | ---: | ---: |
| BHD | 181 | 13 |
| NOAA | 1,487 | 3 |
| Total | 1,668 (99.05%) | 16 (0.95%) |

V2 is dominated by A05 in this cohort. The selector was designed for
image enhancement (predicted relative SSIM), not classification accuracy.
Therefore V2's better classification retention than V1 does not establish
that adaptive selection is superior to fixed A05 or fixed M2C. A direct,
pre-specified fixed-method ablation would be required; do not tune the
selector or classifier on these validation outcomes and call them test
results.

## System decision and limitations

Keep classifier inference on original pixels; retain V1/V2 as optional
visual enhancement and separate outputs. Under the frozen original-trained
classifier, the hypothesis that enhancement improves binary coral
classification is not supported by this experiment. It is not evidence
that enhancement can never improve classification; training on matched
enhanced inputs and new untouched test cohorts would be a separate study.

This is a historical **validation** cohort, not an independent final test.
BHD has 154 reported groups for 194 images; NOAA has 1,490 reported groups
for 1,490 images, but site/source-photo independence is not established.
Counts and metrics are descriptive; no image-level independence assumption,
significance claim or field-readiness claim is made. The application remains
a research prototype, not a biological diagnosis tool.

WP7.4 fixed paired evaluation is complete. WP8 local automated/browser tests
and user-assisted macOS Safari functional smoke checks are documented in
[local validation](WP7_WP8_VALIDATION.md). One earlier intermittent classifier
availability issue remains unexplained; no production reliability claim is
made. Publication remains deferred. No deployment branch or live application
was modified.
