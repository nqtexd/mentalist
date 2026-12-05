# Architecture

The browser uses a same-origin API. Vite forwards development requests and Nginx handles production requests. Browser preferences and manual submission checks use local storage. Dataset and evaluation state use SQLite and survive browser restarts.

## Data flow

1. A Pydantic configuration validates family choices and size limits. The generator constructs six literal fields for each source. A separate comparison function produces the answer and rationale.
2. Pillow draws a 1000 × 510 PNG. The renderer returns package critical-region coordinates in the transformed image. Validation checks both structured records and regenerated pixels before the dataset transaction commits.
3. Dataset IDs scope question IDs across generations. SQLite stores configuration, timestamps, version, source records, review status, experiment settings, planned IDs and scored responses. PNG files live under `DATA_DIR/datasets/<dataset-id>/`. ZIP export assembles a complete manifest plus portable image paths.
4. One asynchronous evaluation run may be active at a time. The worker claims cases from an in-process iterator, calls a configured provider with bounded concurrency, and commits one record per finished question. A primary key enforces one result per run/question.
5. Analytics aggregate persisted records on demand. Downloaded report snapshots also persist under `DATA_DIR/reports/<run-id>/`. Report generation escapes HTML and protects spreadsheet CSV text cells from leading formula characters.

## HTTP surface

The interactive OpenAPI specification is available at `/docs` on the local backend. Core resources are:

| Resource | Operations |
|---|---|
| /api/health, /api/models | Check database, artifact directory, counts, backend key presence and model identifiers |
| /api/datasets, /api/datasets/generate | List datasets and create a validated benchmark |
| /api/datasets/{id} | Read or delete a dataset. Saved runs protect their source evidence |
| /api/datasets/{id}/cases, /export | Page through cases or download a ZIP |
| /api/cases/{id}, /image, /review | Read source, serve pixels, flag or restore eligibility |
| /api/evaluations, /api/evaluations/{id} | Start or inspect experiments |
| /api/evaluations/{id}/results, /cancel | Page through outcomes or stop dispatch |
| /api/analytics/overview, /comparison, /failures | Aggregate records, intersect shared cases, filter outcomes |
| /api/reports/{id} | Export a format selected by query parameter |

API case, result and failure lists accept offset and limit. Browser polling refreshes real counters. The run stores its planned IDs so that interrupted coverage remains auditable.

## Operations

Set DATA_DIR for images and reports. DATABASE_URL accepts a SQLite URL. Blank values use the project data directory. Use a single worker process per database. Startup marks unfinished runs interrupted and retains their completed records. Restarting an experiment requires an explicit new run. Keep this local single-user service bound to loopback.
