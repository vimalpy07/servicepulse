# ServicePulse — Operations Intelligence Dashboard

## Overview

ServicePulse helps an operations lead review historical traffic, identify rising error rates or latency and investigate a service over a selected period.

## Quick start

Use Python 3.11 or newer from the project root.

**Required evaluator setup.** The original assessment dataset is intentionally excluded from Git because redistribution permission is unconfirmed. A fresh clone requires an authorized copy. Create the `data/` directory in the project root and place the unchanged file at `data/service-usage.json` before starting the application or running the full test suite. The application does not download or generate a replacement.

The API and static-serving tests load the application during collection. The data loader integration test also reads the supplied file. The synthetic analytics tests can run independently with `python -m pytest -q tests/test_analytics.py`.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

With the environment active, start the dashboard and API together.

```sh
python run.py
```

Open [the dashboard](http://127.0.0.1:8000/) or [interactive API docs](http://127.0.0.1:8000/docs). Use Ctrl+C to stop. Run `python -m pytest -q` to test. Port 8000 must be free.

## Key features

- Review requests, weighted error rate and validated cost. The small lines show daily values for the selected period.
- Choose **Investigate service** to view daily p95 alongside request and error trends. Open **View daily data** for exact values and gaps.
- Filter by inclusive dates, sort the service table or select a service by name. **Reset filters** restores the full period.
- Compare filtered coverage with dataset-wide cleaning decisions. An unavailable quality report can be retried independently.

## Architecture

Raw JSON → Validation and cleaning → Analytics → FastAPI → Browser dashboard

At startup, `app/data_loader.py` validates and cleans an in-memory copy. `app/analytics.py` calculates summaries and comparisons. FastAPI in `app/main.py` provides typed request validation, API documentation and static file serving through one process. Vanilla JavaScript keeps the UI build-free and renders the same metrics the API provides. Restart after changing the source file.

Chart.js 4.4.9 ([MIT](app/static/vendor/Chart.js-LICENSE)) and Swagger UI 5.21.0 ([Apache 2.0](app/static/vendor/swagger/LICENSE), [notice](app/static/vendor/swagger/NOTICE)) are bundled locally. No external requests are needed to use the dashboard or Swagger UI after installation.

## Data handling

The loader validates required fields, dates, identifiers and numeric ranges in memory. It sorts observations by date and service and reports exclusions separately from gaps.

- Count exact duplicate rows once. Quarantine conflicting daily records and unrecognized labels. Guessing a service from traffic or letter case could misattribute its requests.
- Keep missing latency null. Exclude missing or negative costs only from cost calculations. A negative charge could be a credit, but the input does not establish its meaning.
- Preserve valid fields and leave missing service-days unavailable. The original file stays unchanged.

## Metric definitions

| Metric | Calculation |
|---|---|
| Requests | Sum accepted request counts. |
| Weighted error rate | 100 × total errors / total requests. Undefined for zero requests. |
| Validated operational cost | Sum valid USD amounts using decimal arithmetic. |
| Median daily p95 | Median of a service’s available daily p95 values. Daily percentiles cannot reconstruct a request-level p95. |
| Observation coverage | Accepted service-days / expected service-days within the selected snapshot dates. |

Unavailable measurements appear as gaps or dashes. Partial totals exclude missing observations.

## Degradation detection

Each service compares the seven calendar days ending on the selected end date with the preceding seven, using only selected observations. Each metric needs five usable days per window. Zero-traffic days cannot establish error rates. A zero baseline skips that metric because relative change is undefined.

Both rules require at least 50% growth. Weighted error rate must also rise by at least 0.2 percentage points (pp). Latency uses the median daily p95. These are review heuristics. A service can have one comparable metric and insufficient evidence for the other. An absence of alerts does not guarantee stability.

## API endpoints

| GET route | Response |
|---|---|
| `/api/health` | Application readiness |
| `/api/services` | Canonical services and date bounds |
| `/api/dashboard` | Filters, KPIs, service summaries, daily trends, insights and coverage |
| `/api/data-quality` | Dataset-wide exclusions, source row numbers and missing service-days |
| `/openapi.json` | API schema |

Use optional `service`, `start_date` and `end_date` parameters on `/api/dashboard`. Use a canonical identifier from `/api/services` and inclusive YYYY-MM-DD dates. Invalid services, malformed dates and reversed ranges return 422. Valid empty selections return 200 with null metrics.

## Testing

```sh
python -m pytest -q
python -m pip check
```

The integration tests derive reference values from the authorized local JSON. Tests cover cleaning, calculations, alert boundaries, API responses and local asset serving. Separate browser checks covered filters, sorting, retries, missing values and delayed responses. Browser automation tools are unnecessary for startup or pytest.

## How Codex was used

The developer specified the assessment goals, approved the architecture and phased implementation, refined the handling of ambiguous records and accepted the desktop design. Codex assisted with planning, inspected the raw data independently, implemented the backend and dashboard, wrote and ran tests, automated browser checks and prepared the documentation. During final QA, Codex reproduced and corrected a date underflow and a misleading comparison status for incomplete windows.

## Trade-offs and limitations

The application reads a historical snapshot into memory. It has no persistent database or live monitoring. The canonical service list, calendar and one-observation-per-service-day assumption are specific to this assessment. Missing days limit comparisons and alert thresholds need operational calibration.

Chrome was tested at 1440, 1024, 768 and 390 CSS pixels. Edge received a startup and investigation smoke test. Keyboard and layout checks were limited to desktop browser automation. Physical devices, screen readers, Firefox, Safari, macOS and Linux were not tested. No formal accessibility audit was performed.

## What I would improve next

Require stable upstream service IDs and an explicit data-quality contract for daily uniqueness, field availability and billing credits. Stable IDs would resolve ambiguous labels without guessing from traffic patterns.
