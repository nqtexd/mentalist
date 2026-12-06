# Mentalist

**Testing what AI sees. Exposing what AI misses.**

Mentalist is a local visual AI evaluation workspace for Innodata AI Hackathon 2026, Track 2. It turns seeded synthetic medication orders and package labels into image questions with deterministic answers, then measures how vision models handle literal discrepancies and missing evidence.

**Research benchmark only. Synthetic medication data. Not intended for clinical decision-making.**

## Start locally

Use Python 3.11+ with a Pillow 12.3 wheel, Node.js 22.12+ or 24, and npm. The following commands use PowerShell from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt
npm.cmd --prefix frontend ci
Copy-Item .env.example .env
.\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000
```

In a second terminal from the same root:

```powershell
npm.cmd --prefix frontend run dev
```

Open [the workspace](http://127.0.0.1:5173). The development server proxies API traffic to port 8000. On macOS/Linux use `python3 -m venv .venv`, `.venv/bin/python`, `cp .env.example .env`, and `npm` in the equivalent commands. Copy the environment template on first setup only.

## Start with Docker Compose

```sh
docker compose up --build -d
docker compose ps
```

Open [the containerized workspace](http://127.0.0.1:8080). Nginx serves the compiled UI and forwards API requests to one FastAPI process. The named volume holds the SQLite database, images and reports. Use `docker compose down` to stop the stack and retain its volume. On this Windows machine the Docker engine and Compose CLI are available in Ubuntu via `wsl -d Ubuntu -- docker compose ...`. Local and containerized workspaces have separate stores.

## Generate and inspect

1. In **Dataset Studio**, select a scenario count, task families, seed, difficulty and perturbations. Each counterfactual base scenario produces two questions. Generation caps base scenarios at 200.
2. Generate the benchmark. Open a thumbnail, zoom in, highlight the package critical region, and inspect the question, source JSON and rationale. Flag questionable images to exclude them from new evaluations.
3. Export the dataset ZIP, including PNGs, configuration, scenario seeds, answer keys, review flags, geometry and pair links. Generation and inspection work offline after installation.

## Configure and evaluate

For Groq, set `GROQ_API_KEY` and `GROQ_VISION_MODEL` to an available [Groq vision model](https://console.groq.com/docs/vision) supporting JSON mode. Restart the backend and choose Groq in Evaluation Lab.

Edit the project-root `.env`. Supply either `OPENAI_API_KEY` and `OPENAI_VISION_MODEL`, or `GEMINI_API_KEY` and `GEMINI_VISION_MODEL`. Select an account-accessible model that accepts image inputs and structured JSON outputs. The identifiers are configurable. Restart the local backend or run `docker compose up -d --force-recreate backend` after a change. Settings shows configuration presence. Credential validity is determined by the provider during a request.

In **Evaluation Lab**, select a saved dataset, provider, question count and request settings. The default run requests five images, with concurrency one and zero retries. Leave temperature blank for the provider default. Provider calls may incur account charges. The worker records actual output, parsed decision, optional confidence, outcome, elapsed time and attempts. Progress counts persisted outcomes. Cancellation stops dispatch and lets in-flight requests finish.

**Failure Explorer** links decisions to pixels and response text. **Model Comparison** restricts paired metrics to valid responses on shared saved question IDs. **Reports** exports CSV, JSON, metrics, failure records, Markdown and printable HTML. Open the downloaded HTML in a browser to print it to PDF.

## Architecture

```mermaid
flowchart LR
    UI[React research workspace] --> API[FastAPI]
    API --> G[Seeded source generator]
    G --> O[Comparison oracle]
    G --> P[Pillow renderer]
    O --> V[Validator]
    P --> V
    V --> DB[(SQLite and local PNGs)]
    DB --> W[Bounded evaluation worker]
    W --> A[OpenAI or Gemini SDK]
    A --> W
    W --> DB
    DB --> M[Metrics and reports]
    M --> UI
```

The UI uses React, TypeScript, Vite, Tailwind, a shadcn-style Radix/CVA button, Lucide, Recharts, React Router and TanStack Query. The backend uses Python, FastAPI, Pydantic, Pillow and SQLite. Source data and answer keys stay on the local research side of the provider boundary.

## Interpret results

Accuracy is correct decisions divided by valid decisions. The unsafe false-match rate counts MATCH decisions on known mismatches divided by all valid known mismatches. Invalid JSON, request errors, and missing denominators are shown separately. Changing-answer pairs measure both decisions being correct. Same-answer visual pairs measure both agreement and correctness. Consult [evaluation definitions](docs/evaluation.md) for denominators and coverage.

## Test and reproduce

```powershell
.\.venv\Scripts\python -m pytest -q
npm.cmd --prefix frontend run build
.\.venv\Scripts\python scripts/generate_sample.py
.\.venv\Scripts\python scripts/run_validation.py data/sample.zip
cd frontend
npx.cmd playwright install chromium
npm.cmd test
```

With Microsoft Edge installed, PowerShell users can set `$env:RXGUARD_BROWSER='msedge'` before running browser tests. Browser tests start isolated services on ports 8093 and 5193. SDK tests use fixtures and temporary databases. No automated test spends API credits or contributes dashboard findings.

The standalone sample contains 20 base scenarios and 22 questions with seed 42. To regenerate the same pixels, keep category and transformation order, configuration, generator version and rendering dependency versions fixed. Dataset UUIDs and creation times distinguish independent generations. For fair model comparisons, use the same saved dataset. Preserve the ZIP to retain the exact presented evidence.

## Submission materials

- [Architecture, persistence and API](docs/architecture.md)
- [Scientific methodology and manual review](docs/methodology.md)
- [Metrics, error handling and fair comparison](docs/evaluation.md)
- [Scientific and deployment limitations](docs/limitations.md)
- [Track 2 deliverable map and slide outline](docs/submission.md)
- [Presenter script](docs/demo_script.md)
- [Validation evidence](docs/validation.md)

The implementation measures performance only after a configured live model returns decisions. The first-launch workspace contains no empirical model findings.

## Vercel deployment

Deploy the repository root. Vercel builds the React UI and routes /api requests to the Python function. Connect a Postgres integration from the Vercel Marketplace and enable its DATABASE_URL or POSTGRES_URL for Production. Postgres stores benchmark metadata, validated PNG bytes, review flags and evaluation records. The local SQLite workflow remains available. Set provider credentials in Vercel environment settings and redeploy. Enable deployment protection for access-controlled evaluations. Hosted runs execute inside a bounded request and reject configurations exceeding the function budget.

## Harbor coding tasks (Track 1)

Open **Coding Task Factory** in the running application to generate Harbor 0.25.0 packages. Five distinct feature tasks target a clean Click release. The [Track 1 guide](docs/track1.md) explains local generation, Docker verification, grading, and the task contracts.
