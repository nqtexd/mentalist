# Limitations

**Research benchmark only. Synthetic medication data. Not intended for clinical decision-making.**

The benchmark covers structured, English-language, two-panel graphics with a small fictional vocabulary, typed fields and controlled transformations. Real packaging, handwriting, camera capture, multilingual labels and clinical workflows introduce variability beyond this design. Route and instruction tokens are used only for literal comparison.

The renderer and pixel validator share code. Structural checks cannot prove human readability. Human review and review flags support screening difficult specimens. Single digits, a fixed layout and repeated strings may create shortcuts. Simple prefixes of small datasets can be unbalanced. Use larger, reviewed cohorts before interpreting differences.

Accuracy is conditional on valid responses. Models that often return invalid output can appear stronger on this restricted subset. Paired comparisons can shrink that subset further. Account for response coverage, missing pair members and full-run error counts. Accuracy by perturbation is observational where several transformations co-occur.

A model snapshot, service behavior, temperature support, refusal behavior and token limits depend on the configured provider. Identical input images do not guarantee identical provider responses. Latency includes network and retry delays. No live provider performance has been established by the included tests.

This MVP uses one local application process, bounded datasets, on-demand aggregations and browser-local preferences. Retain exported files for immutable experiment snapshots. The application has no accounts, access control, clinical validation or diagnostic function. An authenticated multi-user service would require a separate deployment design.
