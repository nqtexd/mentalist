# Validation evidence

## Executed checks

| Check | Observed outcome |
|---|---|
| Python tests | 24 passed, using temporary databases and mocked provider calls |
| TypeScript and Vite production build | Passed on Windows and in the Linux frontend build container |
| Playwright browser tests | 4 passed in Microsoft Edge |
| Standalone sample | Seed 42, 20 base scenarios, 22 validated PNGs across all seven task families |
| Offline archive validation | All 22 images, deterministic answer keys, bounding boxes and pair links passed |
| Desktop review | Overview inspected at 1440 × 960, with empty research metrics and illustrative specimen clearly identified |
| Mobile review | All eight routes checked at 390 × 844 for horizontal document overflow |
| Container smoke test | Compiled app served at /datasets, same-origin health request succeeded, six PNGs exported from four base scenarios |
| Persistence | The containerized dataset remained available after restarting the backend |
| Live providers | Neither backend provider was configured during verification. No empirical provider performance was measured |

The clean Linux build exposed an incompatibility in a newer FastAPI release's telemetry path. The requirements now pin the FastAPI version exercised by both the local suite and the working container deployment.

## What the tests cover

Generator checks exercise all seven categories, seed determinism, image integrity, critical rectangles and controlled pairs. Mutations corrupt a label, remove a pair member or replace the rendered evidence. Scoring tests cover class-specific denominators, consistent-but-incorrect pairs, incomplete pairs and missing values.

API tests create datasets, fetch images, flag samples, export archives, reject bad inputs, protect datasets referenced by runs and generate every report format. Mock SDK calls inspect provider arguments and handle malformed JSON, missing confidence, timeout, rate limit, authentication error and retry behavior. Lifecycle tests check cancellation with one in-flight request, restart interruption, shared case selection and preservation of recorded work.

Browser tests generate actual images through the UI, inspect a pair, flag a specimen, download a ZIP, verify missing-key behavior, navigate on mobile, persist preferences and exercise offline feedback. One isolated browser fixture verifies how a false match is displayed. Test records never enter either demonstration database.

## Visual sample review

The first eight images in the sample cover each family and both sides of the first controlled pair. Inspection confirmed the intended name and unit differences, identical strength control, full instruction mask, printed-date difference and the change from 50 to 500 in the package strength. This was a specimen review, not an independent blinded study of all readable cases.

## Reproduce

Run the test, build and sample commands in the README. To prepare a distributable archive after validation, run:

```powershell
.\.venv\Scripts\python scripts/export_submission.py
```

The script writes `data/mentalist-submission.zip` with reviewed source file patterns, setup instructions, documentation and the sample archive. Runtime databases, credentials and test responses are excluded.
