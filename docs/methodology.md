# Benchmark methodology

## Construction

A fixed seed and base index select fictional product text, numeric values, explicit units, route, synthetic instruction and ISO printed date. Task families cycle in the configured order. Repeated cycles vary requested fields, answer classes and date rules. Very small datasets may omit a family or answer class. An ordinary scenario contributes one question. A counterfactual contributes two.

| Family | Decision |
|---|---|
| Name | Exact comparison of visually similar fictional identifiers |
| Strength | Literal numeric comparison |
| Unit | Exact comparison of printed units |
| Instructions | Agreement on both route and instruction |
| Expiry | Exact date agreement or package date on/after the cutoff stated in the question |
| Visibility | Required package information fully covered, interleaved with readable controls |
| Counterfactual | One strength edit flips the answer, or a background change preserves it |

The inclusive cutoff for threshold tasks is 2026-06-01. Printed-date tasks use ISO dates. The oracle compares requested fields and performs no unit conversion. Both members of a pair use the same random choices, layout, question and nuisance conditions. The A/B identifiers appear in the researcher interface and filenames outside the inference payload.

## Perturbations and review

Easy images use the base layout. Medium samples one enabled transformation and hard samples up to three. Mixed selects per base scenario. Font weight, size, background, mild rotation, glare, blur, footer masking, contrast and distracting lot text vary the image. Full critical-field occlusion is generated independently as part of the visibility task. A visual-only pair changes the background even when other perturbations are disabled.

The validator recomputes the label, checks both source dictionaries and dates, re-renders the source, compares RGB pixels, checks dimensions and critical rectangles, and checks pair structure and changed fields. This catches corrupted artifacts and metadata inconsistencies. Re-rendering shares the rendering implementation, so human review is still necessary to catch renderer design errors.

For a reproducible review, export the ZIP, record generator version and seed, then inspect each family separately in Dataset Studio. Read the question, compare the two visible sources at fit and zoom, and record an independent answer before opening the source JSON. Toggle critical regions to assess coverage. For each pair, inspect both images and verify the declared change. Flag a specimen when a readable value is hard to resolve or the question appears ambiguous. Flagging excludes it from future selections. A stored run retains its historical outcomes.

## Mutation checks

Automated tests replace an answer key, remove one member of a pair and replace an image with a blank PNG. The validator must reject each mutation. The expiry boundary test checks the cutoff day and the day before.
