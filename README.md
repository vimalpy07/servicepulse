# ServicePulse — Service Performance & Cost Analytics Dashboard

ServicePulse is a compact, portfolio-ready web application for reviewing historical service traffic, error rates, latency, and operational cost. It combines a typed FastAPI backend, a deterministic synthetic dataset generator, transparent data-quality checks, and a responsive vanilla JavaScript dashboard.

**Live demo:** <https://servicepulse-ibgs.onrender.com> · **API documentation:** <https://servicepulse-ibgs.onrender.com/docs> · **Release:** [v1.0.0 on GitHub](https://github.com/vimalpy07/servicepulse/releases/tag/v1.0.0)

> **Free-tier hosting notice:** ServicePulse runs on the Render Free plan. The service sleeps after 15 minutes without traffic. The first request after sleep can take about one minute. The synthetic dataset is generated again at each start, so demo data does not persist.

> **Synthetic data disclosure:** ServicePulse ships with a deterministic synthetic data generator. The default dataset is generated locally on first start and contains 240 synthetic observations (8 services × 30 days). It contains no real traffic and no proprietary or customer data. The data file is untracked by Git.

## Screenshots

Both screenshots show the deterministic synthetic dataset.

**Desktop dashboard (1440 px)**

![ServicePulse desktop dashboard showing synthetic data](docs/images/desktop-1440.png)

**Mobile dashboard (390 px)**

![ServicePulse mobile dashboard showing synthetic data](docs/images/mobile-390.png)

## Live deployment

ServicePulse v1.0.0 is live at <https://servicepulse-ibgs.onrender.com>. The public demo uses the deterministic synthetic dataset.

| Item | Value |
|---|---|
| Deployment status | Live on Render Free Web Service |
| Platform | Render Web Service with the native Python runtime, Free plan |
| Live demo | <https://servicepulse-ibgs.onrender.com> |
| API documentation | <https://servicepulse-ibgs.onrender.com/docs> |
| Repository | <https://github.com/vimalpy07/servicepulse> |
| Release | [v1.0.0](https://github.com/vimalpy07/servicepulse/releases/tag/v1.0.0) |
| Branch | `main` |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Environment variables | `PYTHON_VERSION=3.11.9`; Render sets `PORT` |
| Health check | `/api/health` |
| Database, secrets, config files | None; no `render.yaml`, Dockerfile, or Procfile is needed |

### Free-tier limits

- The Free plan gives the service 0.1 CPU and 512 MB RAM.
- The service sleeps after 15 minutes with no inbound traffic. The first request after sleep can take about one minute.
- Local files are lost when the service sleeps, restarts, or redeploys. Startup generates `data/service-usage.json` again from the fixed synthetic seed.
- The Free plan includes 750 instance hours per workspace each month. A sleeping service uses no instance hours.

### Verified live results (2026-12-23)

| Check | Result |
|---|---|
| `GET /api/health` | HTTP 200; `{"status":"ok","source":"synthetic","synthetic":true}` |
| `GET /api/dashboard` (default range) | 240 observations, 8 services, 30 days; 450,962 requests; 1,984 errors; 0.440% weighted error rate; $101.51 simulated cost; 100% coverage; 2 degradation insights for `search` |
| `GET /api/dashboard?service=search&start_date=2026-10-01&end_date=2026-10-30` | HTTP 200; 88,214 requests; 408 errors; 0.463% weighted error rate; $15.85 simulated cost |
| `GET /api/data-quality` | HTTP 200; 240 raw records, 240 accepted, 0 quarantined; `synthetic` true |
| `GET /api/dashboard?service=nope` and reversed dates | HTTP 422 |
| `GET /`, `/docs`, `/openapi.json`, bundled Chart.js and Swagger UI files | HTTP 200 |
| Dashboard in headless Chrome | Page loaded with title `ServicePulse · Operations overview` |

These checks ran against the public HTTPS URL. Interactive browser checks for filters, reset, service investigation, and mobile layout were not repeated against the live URL.

## Features

- **Request and error analytics** — total requests, total errors, and weighted error rate for any date range and service.
- **Cost analytics** — validated USD cost totals using decimal arithmetic; invalid or negative costs are excluded with a visible explanation.
- **Latency analytics** — median of daily p95 latency values, with missing values kept as gaps instead of guessed.
- **Degradation detection** — compares the latest seven days with the previous seven days for weighted error rate and median daily p95 latency.
- **Interactive dashboard** — KPI cards, charts, alerts, sortable service table, daily data table, date and service filters, retry states, and a data-quality panel.
- **Data validation** — detects duplicates, conflicting service-days, unknown service labels, missing latency, invalid costs, malformed records, and missing service-days.
- **Local assets only** — Chart.js and Swagger UI are bundled locally, so the dashboard and API docs make no external requests after installation.
- **Responsive layout** — tested in Chromium at desktop (1440 px) and mobile (390 px) viewport widths.
- **Automated tests** — deterministic generator, validation, cleaning, analytics, API endpoints, static assets, and startup without a dataset.

## Quick start

Requirements: Python 3.11 or newer.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Open the dashboard at <http://127.0.0.1:8000/> and the API documentation at <http://127.0.0.1:8000/docs>. Stop the server with Ctrl+C.

The server reads optional `HOST` and `PORT` environment variables. Defaults are `127.0.0.1` and `8000`.

```sh
HOST=0.0.0.0 PORT=8000 python run.py
```

On Windows PowerShell:

```powershell
$env:HOST = "0.0.0.0"; $env:PORT = "8000"; python run.py
```

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for the Render deployment configuration and production notes.

### Generate the synthetic dataset manually

The application generates `data/service-usage.json` automatically when the file is missing. To create it explicitly:

```sh
python -m app.synthetic
```

The generator uses a fixed seed, so every run produces identical records. It refuses to overwrite an existing file. To write to another location, use `python -m app.synthetic --output path/to/file.json`; existing target files are still never overwritten. Delete the file yourself before regenerating it.

### Run the tests

```sh
python -m pytest -q
python -m pip check
```

## Synthetic data and custom datasets

- The default dataset path is `data/service-usage.json`. It is ignored by `.gitignore` and is never committed.
- When the default file is missing, startup generates it with `app/synthetic.py` and labels it **Synthetic dataset** in the API and dashboard.
- An existing default file is never overwritten automatically.
- To use your own authorized dataset, place a JSON array at `data/service-usage.json` with the same schema. Only use data you are allowed to process and redistribute where required. The application labels a file that does not match the generator output as **Local dataset**.
- Deliberately invalid records for validation tests live separately in `tests/fixtures/`. They are synthetic test fixtures and are not part of the generated dataset.

### Dataset schema

Each record is a JSON object:

| Field | Type | Rule |
|---|---|---|
| `date` | string | `YYYY-MM-DD` within the available range (2026-10-01 to 2026-10-30). |
| `service` | string | Must match one of the canonical service names from `app/data_loader.py`. |
| `region` | string | Non-empty string. |
| `requests` | integer | `>= 0`. |
| `errors` | integer | `0 <= errors <= requests`. |
| `p95_ms` | number or `null` | Non-negative finite number. |
| `cost_usd` | number or `null` | Finite number. Missing or negative values are excluded from cost totals. |

## Data validation and cleaning

The loader validates and cleans records in memory. The source file is never modified.

- Exact duplicate rows are counted once.
- Conflicting observations for the same service and day are quarantined.
- Unrecognized service labels are quarantined; the loader never guesses a service from traffic or letter case.
- Missing latency stays `null` and is excluded from latency statistics.
- Missing or negative costs are set to `null` only for cost calculations; other valid fields in the record are kept.
- Missing service-days are reported as coverage gaps and are not filled with invented values.

Every exclusion is exposed in `GET /api/data-quality` and in the dashboard's **Data quality & coverage** panel.

## Architecture

```text
Synthetic generator or local JSON
        │
        ▼
app/data_loader.py  →  validation, cleaning, quality report
        │
        ▼
app/analytics.py    →  KPIs, service summaries, trends, coverage, insights
        │
        ▼
app/main.py         →  FastAPI routes, OpenAPI docs, static file serving
        │
        ▼
app/static/         →  HTML, CSS, vanilla JavaScript, Chart.js
```

| Path | Purpose |
|---|---|
| `app/main.py` | FastAPI application, routes, version `1.0.0`. |
| `app/data_loader.py` | Dataset schema constants, validation, cleaning, loading, auto-generation hook. |
| `app/analytics.py` | All metric calculations and degradation rules. |
| `app/synthetic.py` | Deterministic standard-library generator and safe writer. |
| `app/static/` | Dashboard frontend and locally bundled vendor assets with licenses. |
| `run.py` | Local server entry point with `HOST` and `PORT` support. |
| `tests/` | Automated tests and synthetic invalid-record fixtures. |
| `docs/` | Architecture, roadmap, project state, test report, and deployment notes. |

More detail is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## API endpoints

| Method | Route | Purpose |
|---|---|---|
| GET | `/` | Dashboard page. |
| GET | `/docs` | Local Swagger UI API documentation. |
| GET | `/openapi.json` | OpenAPI schema. |
| GET | `/api/health` | Readiness status and dataset source (`synthetic` true or false). |
| GET | `/api/services` | Canonical service names and available date range. |
| GET | `/api/dashboard` | Filtered KPIs, service summaries, daily trends, insights, and coverage. |
| GET | `/api/data-quality` | Dataset-wide cleaning report, missing service-days, and source label. |

`GET /api/dashboard` accepts optional `service`, `start_date`, and `end_date` query parameters. Dates are inclusive and use `YYYY-MM-DD`. A service must be a canonical identifier from `/api/services`. Invalid services, malformed dates, and reversed date ranges return HTTP 422. Valid selections outside the dataset range return HTTP 200 with empty trends and null metrics.

Example:

```text
GET /api/dashboard?service=search&start_date=2026-10-01&end_date=2026-10-30
```

## Metric definitions

| Metric | Calculation |
|---|---|
| Requests | Sum of accepted request counts. |
| Errors | Sum of accepted error counts. |
| Weighted error rate | `100 × total errors / total requests`. Undefined (`null`) when requests are zero. |
| Validated operational cost | Sum of valid USD costs using decimal arithmetic. |
| Median daily p95 | Median of a service's available daily p95 latency values. Daily percentiles cannot reconstruct a request-level p95. |
| Observation coverage | Accepted service-days divided by expected service-days for the selected dates and services. |

Unavailable measurements appear as gaps, null values, or dashes. Partial totals exclude missing observations.

## Degradation detection

Each service compares the seven calendar days ending on the selected end date with the preceding seven days. Each metric needs at least five usable days in each window.

- **Weighted error rate** needs at least 50% growth and an absolute rise of at least 0.2 percentage points.
- **Median daily p95 latency** needs at least 50% growth.
- A zero baseline skips the metric because relative change is undefined.
- A service may have enough data for one metric and not the other.

These rules are review heuristics, not incident guarantees. No alert does not prove that a service is healthy.

## Testing

```sh
python -m pytest -q
```

Current result: **44 passed**. Tests cover deterministic generation, data validation, duplicate and conflict handling, missing values, analytics, degradation thresholds, API endpoints, static asset serving, and automatic dataset creation on a clean checkout. See [docs/TEST_REPORT.md](docs/TEST_REPORT.md) for commands, outputs, and unverified items.

## Limitations

- Data is a single historical snapshot loaded into memory at startup. There is no database and no live monitoring.
- The canonical service list, date range, and one-observation-per-service-day assumption are defined in `app/data_loader.py` for this dataset.
- Degradation thresholds are simple heuristics that need operational calibration.
- No authentication, multi-user access, or write operations exist. The API is read-only.
- The frontend is tested with desktop Chromium. Firefox, Safari, physical devices, and screen readers were not verified.
- The dataset must be generated or supplied locally; the repository does not store data files.

## Future vision (documentation only)

ServicePulse is designed as a foundation that could later grow beyond one synthetic dataset. The following integrations are **planned ideas only** and are **not implemented**:

- **Cloud platforms:** AWS, Azure, Google Cloud, Oracle Cloud, DigitalOcean, Firebase, Cloudflare.
- **Deployment platforms:** Vercel and Railway (planned). Render hosts the current public demo.
- **Containers and orchestration:** Docker, Kubernetes.
- **Observability:** Prometheus, OpenTelemetry.
- **Infrastructure:** on-premises infrastructure, custom APIs, and webhooks.

No cloud SDKs, credentials, collectors, or network integrations are included in v1.0.0. See [docs/ROADMAP.md](docs/ROADMAP.md).

## Data and redistribution

- No proprietary, assessment, customer, or production dataset is included in this repository or its Git history.
- The default dataset is generated by deterministic code from fixed constants and a fixed random seed.
- `data/service-usage.json` is ignored so local real or authorized data cannot be committed by accident.
- A public repository does not grant permission to redistribute third-party data. Only add datasets that you are authorized to use and share.

## Third-party assets

- Chart.js 4.4.9 — MIT License, see `app/static/vendor/Chart.js-LICENSE`.
- Swagger UI 5.21.0 — Apache License 2.0, see `app/static/vendor/swagger/LICENSE` and `NOTICE`.

No project-level license file has been selected yet.

## Documentation map

- [AGENTS.md](AGENTS.md) — working rules for AI coding agents.
- [LEARNING.md](LEARNING.md) — beginner-friendly explanations of the code and changes.
- [CHANGELOG.md](CHANGELOG.md) — release history.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — modules, data flow, and metrics.
- [docs/ROADMAP.md](docs/ROADMAP.md) — planned direction and future vision.
- [docs/PROJECT_STATE.md](docs/PROJECT_STATE.md) — current verified state and pending steps.
- [docs/TEST_REPORT.md](docs/TEST_REPORT.md) — actual test, browser, and security results.
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — Render deployment configuration, production start command, and environment variables.
