# Project State

Last updated: 2026-12-23

## Current status

- Repository: `https://github.com/vimalpy07/servicepulse`
- Branch: `main`
- Version: `1.0.0`
- Release: <https://github.com/vimalpy07/servicepulse/releases/tag/v1.0.0> (published 2026-12-23)
- Merge commit: `64cd3a6` (PR #1, release v1.0.0)
- Live demo: <https://servicepulse-ibgs.onrender.com>
- API documentation: <https://servicepulse-ibgs.onrender.com/docs>
- Deployment status: Live on Render Free Web Service
- Original assessment dataset: not present on disk and never committed.

## Deployed application

ServicePulse v1.0.0 is released on GitHub and deployed on Render. The deployment is documentation-only in the repository: no application code changed, and no platform config file is needed.

### Render configuration

| Setting | Value |
|---|---|
| Platform | Render Web Service, Free plan, native Python runtime |
| Repository and branch | `vimalpy07/servicepulse`, `main` |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Environment variables | `PYTHON_VERSION=3.11.9` (Render supplies `PORT`) |
| Health check path | `/api/health` |
| Database, secrets, config files | None |

### Free-tier behavior

- The Free plan provides 0.1 CPU and 512 MB RAM.
- The service sleeps after 15 minutes without inbound traffic. The next request wakes it, which can take about one minute.
- Local files are lost on sleep, restart, or redeploy. Startup generates `data/service-usage.json` again from the fixed synthetic seed.
- The workspace includes 750 free instance hours per month. Spun-down services use no instance hours.
- The Free plan has no persistent disk. A free rollback can return only to one of the two most recent previous deploys.

### Verified live results (2026-12-23)

| Check | Result |
|---|---|
| `GET /api/health` | HTTP 200; `{"status":"ok","source":"synthetic","synthetic":true}` |
| `GET /api/dashboard` (default range) | 240 observations, 8 services, 30 days; 450,962 requests; 1,984 errors; 0.440% weighted error rate; $101.51 simulated cost; 100% coverage; 2 degradation insights for `search` |
| `GET /api/dashboard?service=search&start_date=2026-10-01&end_date=2026-10-30` | HTTP 200; 88,214 requests; 408 errors; 0.463% weighted error rate; $15.85 simulated cost |
| `GET /api/data-quality` | HTTP 200; 240 raw records, 240 accepted, 0 quarantined; `synthetic` true |
| Invalid service and reversed date range | HTTP 422 for both requests |
| `GET /`, `/docs`, `/openapi.json`, bundled Chart.js and Swagger UI files | HTTP 200 from the public HTTPS URL |
| Dashboard in headless Chrome | Page loaded with title `ServicePulse · Operations overview` |

These checks ran against the public HTTPS URL. Interactive browser checks for filters, reset, service investigation, and mobile layout were not repeated against the live URL.

## Implemented in v1.0.0

- Deterministic synthetic generator (`app/synthetic.py`) producing 240 valid records (8 services × 30 days).
- Automatic generation of `data/service-usage.json` at startup when the default file is missing.
- Explicit overwrite protection via exclusive file creation.
- Synthetic/local dataset labeling in API and dashboard.
- Application version `1.0.0`.
- `HOST` and `PORT` environment variable support in `run.py`.
- Updated tests using synthetic data and `tests/fixtures/` invalid-record fixtures.
- Full documentation set (`README.md`, `AGENTS.md`, `LEARNING.md`, `CHANGELOG.md`, `docs/*`).

### Unchanged core behavior

- Analytics formulas and degradation heuristics in `app/analytics.py`.
- Validation and cleaning rules in `app/data_loader.py`.
- API routes and response shapes (with added `synthetic` and `source` fields).
- Frontend structure and bundled local assets.

## Verification snapshot

| Check | Result |
|---|---|
| `python -m pytest -q` | 44 passed |
| Fresh venv from `requirements.txt` + clean copy without `data/` | Install exit 0; `44 passed in 0.82s`; data auto-generated |
| Clean copy without `data/` — server start | Started; `/api/health` returned synthetic true; data auto-generated |
| `python -m pip check` | No broken requirements |
| `pip-audit -r requirements.txt` | No known vulnerabilities found |
| Deterministic generator | Two independent files and default file share SHA-256 `6bb6c9f3...819e2eaa` |
| Synthetic vs supplied dataset | Default shows `Synthetic dataset`; custom file shows `Local dataset` and stays unchanged |
| Secret scan of working files and history | No credential assignments; docs mention scan keywords only as prose |
| Dataset tracked in Git or history | None |
| Responsive layouts | 390, 768, 1024, 1440 px checked; no page overflow |
| Dashboard interactions | Filters, reset, service details, charts, alert button, daily data, loading/empty/error states checked locally |
| Keyboard and accessibility | Tab focus, visible outline, Enter toggle, labels and ARIA attributes checked |
| Clean screenshots | `docs/images/desktop-1440.png` (1440 × 1700) and `docs/images/mobile-390.png` (390 × 2574), no browser badge |
| Live Render deployment | Public health, API, dashboard, docs, and static asset checks passed (2026-12-23) |

See `docs/TEST_REPORT.md` for local test commands and outputs. See `docs/DEPLOYMENT.md` for the Render configuration and live checks.

## Data files

- `data/service-usage.json` exists locally from auto-generation or test runs.
- It is ignored by `.gitignore` and must not be committed.
- Curated synthetic screenshots are tracked at `docs/images/desktop-1440.png` and `docs/images/mobile-390.png`.
- Working copies under `screenshots/` and temporary browser tooling are ignored by `.gitignore`.

## Pending steps

1. Optionally repeat interactive browser checks (filters, reset, service investigation, mobile layout) against the live URL.
2. Keep the live service on the Free plan, or delete the Render service to stop hosting.

## Known limitations

- The public demo uses synthetic data only; no live cloud integrations exist.
- Historical snapshot only; in-memory processing.
- Free-tier cold starts can take about one minute.
- No live monitoring, database, auth, or cloud integrations.
- Future integrations in `docs/ROADMAP.md` are not implemented.
- Browser checks used Chromium only; no physical devices, Firefox, Safari, or screen reader testing.
- Interactive browser checks were not repeated against the live URL.
- Daily-data table headers do not set `scope="col"` (minor existing accessibility gap).
- No project-level license selected yet; licensing is left to the repository owner.
