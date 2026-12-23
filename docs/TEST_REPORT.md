# Test Report

Date: 2026-12-23
Project: ServicePulse v1.0.0
Environment: Windows, Git Bash, Python 3.11.9, installed packages pinned in `requirements.txt` (fastapi 0.136.1, uvicorn 0.47.0, httpx 0.28.1, pytest 9.1.1).

## 1. Full test suite

Command:

```sh
python -m pytest -q
```

Actual output:

```text
............................................                             [100%]
44 passed in 0.75s
```

Result: **PASS** (exit code 0).

### Coverage by test file

| File | Tests | What it covers |
|---|---|---|
| `tests/test_analytics.py` | 4 | Weighted rates, medians, decimal costs, zero/absent metrics, calendar bounds, degradation thresholds, sparse metrics. |
| `tests/test_data_loader.py` | 20 | Ordering, duplicates, field exclusions, conflicts, unknown labels, malformed values, load failures, deterministic generation, overwrite protection, auto-generation, custom dataset preservation, default synthetic labeling, issue fixtures, malformed fixture. |
| `tests/test_synthetic.py` | 1 | Generated data triggers both degradation metrics for `search`. |
| `tests/test_api.py` | 13 | Discovery endpoints, dashboard totals/trends/insights against independent calculations, quality report, missing latency/cost/day via in-memory rows, invalid query handling, outside-range behavior, first calendar day, comparison-window minimum days. |
| `tests/test_static.py` | 6 | Dashboard HTML, CSS/JS/vendor assets, Chart.js license, local Swagger UI and OpenAPI schema. |

Total: 44 tests.

### Test changes from the previous baseline

- Removed dependency on the missing proprietary assessment dataset.
- Replaced dataset-specific assertions with independent calculations over the deterministic synthetic dataset and hand-checked fixtures.
- Added tests for the generator, overwrite protection, auto-generation, source labeling, fixtures, and missing-data API behavior.
- No tests were deleted to make the suite pass. `tests/test_analytics.py` and `tests/test_static.py` are unchanged.

## 2. Fresh copy without an existing dataset

A temporary copy of the workspace was created from tracked plus new unignored files (no `.git`, no `data/`, no screenshots).

Actual results:

```text
no data directory (fresh)
............................................                             [100%]
44 passed in 0.80s
fresh_pytest_exit=0
```

Server started in the clean copy with `PORT=8123`:

```text
GET /api/health → {"status":"ok","source":"synthetic","synthetic":true}
GET / → 200
GET /static/vendor/chart.umd.min.js → 200
GET /docs → 200
```

The server log showed Uvicorn started, and `data/service-usage.json` (40,600 bytes) was created automatically. The temporary copy was then removed.

## 3. Generator CLI overwrite protection

Command:

```sh
python -m app.synthetic
```

Actual output (file already existed):

```text
Error: Refusing to overwrite existing dataset: D:\Personal_Projects\servicepulse\data\service-usage.json
cli_exit=1
```

Result: **PASS** — existing file was not overwritten.

Dataset summary:

```text
240 synthetic True
insights: [('search', 'error_rate_pct', 138.7), ('search', 'median_daily_p95_ms', 95.0)]
```

## 4. Dashboard browser verification

Tools: packaged Chromium via the local browser preview for interaction checks, and Playwright with installed Google Chrome for clean full-page screenshots.

### Desktop (1440 × 900)

- Page loaded with no console messages and all network requests returned HTTP 200.
- Header label: "Synthetic dataset".
- 3 KPI cards, 2 trend charts (all-services view), 1 degradation alert (`search`), 8 service table rows.
- `innerWidth` 1440; `scrollWidth` 1425 (no horizontal overflow).
- Clean full-page screenshot (1440 × 1700, no browser badge): `docs/images/desktop-1440.png` (tracked for README; working copy in ignored `screenshots/`).

### Mobile (390 × 844)

- Header label: "Synthetic dataset".
- `innerWidth` 390; `scrollWidth` 375 (no horizontal page overflow).
- KPI cards and charts stack to one column; filter controls use two columns plus full-width service/reset controls; alert action button spans the card width.
- Service table scrolls horizontally inside its own panel instead of widening the page.
- Clean full-page screenshot (390 × 2574, no browser badge, Playwright viewport `innerWidth` 390 / `scrollWidth` 390): `docs/images/mobile-390.png` (tracked for README; working copy in ignored `screenshots/`).

### Responsive widths checked

| Width | `scrollWidth` | Cards | Charts | Notes |
|---|---|---|---|---|
| 390 px | 375 px | 1 column | 1 column | Controls 2 columns; table scrolls in panel. |
| 768 px | 753 px | 3 columns | 2 columns | Sparklines and subtitle hidden; controls wrap; table scrolls in panel. |
| 1024 px | 1009 px | 3 columns | 2 columns | Controls single row; table scrolls in panel. |
| 1440 px | 1425 px | 3 columns | 2 columns | Full table fits without inner scroll. |

### Interaction checks

- Date filter (Oct 5–20): immediate loading state shown, charts updated from 30 to 16 points, 16 daily rows, coverage 128 of 128, requests total changed to 240.24K.
- Reset filters button: restored Oct 1–30, 8 rows, 2 charts.
- Service filter (`search`): 3 charts including Daily p95 latency with elevated final seven days, 1 table row, alert details shown, Investigate button hidden while filtered.
- Alert interaction: clicking "Investigate service →" selected `search`, focused the service selector, scrolled to top, and rendered 3 charts.
- Chart updates: Chart.js labels and p95 values changed after filter changes.
- View daily data: button toggled the panel, updated `aria-expanded`, and showed 30 rows.
- Empty/invalid input states: reversed dates show "Start date must be on or before end date."; out-of-range dates show "Choose both dates within the historical dataset."; both include a Reset filters button. The valid "No observations match" path is covered by API tests because every in-range synthetic service-day has data.
- Error state: with the server stopped, the dashboard showed "Unable to load dashboard data. Check the connection and try again." and a Retry button. After restarting the server, Retry loaded the selected service view.

### Keyboard and accessibility checks

- `html lang="en"`, one `main`, one `h1`, `role="status"` message area, table caption, service table `scope="col"` headers and `aria-sort`, scroll region with `role="region"`, `tabindex="0"` and label.
- All SVG icons and chart canvases have `aria-hidden="true"`.
- Tab from the page body moved to the service selector, then the start date input. Keyboard focus showed a visible gold outline (`rgb(255, 204, 104)`).
- Focusing "View daily data" and pressing Enter toggled the panel and changed `aria-expanded` from `true` to `false`.
- Minor existing issue: headers in the generated daily-data table do not set `scope="col"`. Not release-blocking; the table has a caption and text headers.

### Not verified in a browser

- Firefox, Safari, physical mobile devices, and screen readers.
- Keyboard focus order through every table sort button and service table link was not walked step by step.

## 5. Security and dependency checks

### Secret scan

Commands scanned tracked files and every commit in `git rev-list --all` (excluding vendored minified assets):

```sh
git grep -n -I -E "(api[_-]?key|secret|password|passwd|token|AKIA|ghp_|BEGIN (RSA|OPENSSH|EC) PRIVATE KEY|Authorization: Bearer)" -- . ':!app/static/vendor'
```

Actual result: `no matches in tracked files` and `no matches in git history (excluding vendor)`.

### Dataset tracking check

```text
.gitignore:27:data/service-usage.json    data/service-usage.json
.gitignore:30:screenshots/                screenshots/desktop-1440.png
.gitignore:30:screenshots/                screenshots/mobile-390.png
no dataset or screenshot files tracked
```

Historical path listing shows only source, tests, docs, config, and vendor assets. No dataset file was ever committed.

### Dependency checks

```sh
python -m pip check
```

Output: `No broken requirements found.` (exit code 0).

`pip-audit` was installed in a temporary virtual environment and run against `requirements.txt`:

```text
No known vulnerabilities found
pip_audit_exit=0
```

Result: **PASS** — no known vulnerabilities reported for the pinned versions at the time of the audit.

## 6. Final release checks

### Deterministic generation

Two files were generated independently with `python -m app.synthetic --output` and compared with the default file:

```text
6bb6c9f3c7a396bd44196435c1bb4655962c3f1b37a87ffff6a46f08818e2eaa  /tmp/sp-det-a.json
6bb6c9f3c7a396bd44196435c1bb4655962c3f1b37a87ffff6a46f08818e2eaa  /tmp/sp-det-b.json
6bb6c9f3c7a396bd44196435c1bb4655962c3f1b37a87ffff6a46f08818e2eaa  data/service-usage.json
```

A second write to an existing temp file was refused with exit code 1.

### Synthetic versus supplied dataset

A temporary copy with a one-record custom `data/service-usage.json` produced:

```text
GET /api/health → {"status":"ok","source":"local dataset","synthetic":false}
Dashboard header: Local dataset
Quality panel: Local dataset · 1 accepted from 1 records; Missing service-days 239
```

The custom file SHA-256 stayed `5a18da90e0894cd38bec9c7476664765274d0a0fcdc24e08708c9a976ce4f01c` before and after startup. Default synthetic data was labeled `Synthetic dataset` with `synthetic: true`.

### Fresh installation from requirements.txt

A new virtual environment installed `requirements.txt` with exit code 0. `pip check` reported `No broken requirements found.` A clean copy without `data/` ran `44 passed in 0.82s` with that interpreter and auto-generated the dataset (40,600 bytes). `pip-audit -r requirements.txt` in the same environment reported `No known vulnerabilities found` (exit 0).

### README commands verified

- `env -u HOST -u PORT python run.py` bound `127.0.0.1:8000`; `/api/health` returned synthetic true.
- `HOST=0.0.0.0 PORT=8000 python run.py` bound `0.0.0.0:8000`; `/api/health` returned 200.
- `python -m app.synthetic --output PATH` created files and refused overwrite.
- `python -m pytest -q` and `python -m pip check` passed.
- Relative Markdown links in README, AGENTS, LEARNING, CHANGELOG, and docs all resolve to existing files.
- All future-vision terms appear in README and ROADMAP with explicit "planned / not implemented" wording. No cloud or network integration imports exist in app code.
- Windows PowerShell activation and environment-variable syntax was not executed in this Git Bash pass.

## 7. Unresolved findings and limitations

- The original assessment dataset is unavailable locally, so tests cannot verify behavior against that exact file. The cleaning logic itself is preserved and covered by synthetic fixtures.
- No project-level license has been chosen; licensing is left to the repository owner.
- No production hosting environment was deployed or tested.
- Browser verification is limited to Chromium as listed above.
- Daily-data table headers do not set `scope="col"` (minor existing accessibility gap).
