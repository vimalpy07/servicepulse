# LEARNING.md — ServicePulse explained from zero

This file explains the important ideas and changes in ServicePulse in simple English. Each section says **what** it is, **why** we need it, **how** it works, **which files** are involved, and **how you can test it yourself**.

---

## 1. What this project is

ServicePulse is a small web application. It reads historical service data, calculates useful numbers, and shows them in a browser dashboard.

The data flow has five steps:

1. **Data source** — a JSON file with one record per service per day.
2. **Validation and cleaning** (`app/data_loader.py`) — checks each record and removes or quarantines bad data.
3. **Analytics** (`app/analytics.py`) — calculates totals, error rates, latency medians, costs, coverage, and alerts.
4. **API** (`app/main.py`) — sends results to the browser as JSON.
5. **Dashboard** (`app/static/`) — shows cards, charts, alerts, tables, and filters.

**Why:** separating these steps keeps the project easy to read and test. Each file has one job.

---

## 2. Deterministic synthetic data generator

### What it is

A small program that creates a fake dataset. It always creates the **same** 240 records: 8 services × 30 days.

### Why we need it

The project must not contain proprietary or assessment data. A synthetic dataset lets anyone clone the code and run the dashboard immediately. "Deterministic" means the output never changes between runs, so tests and screenshots are repeatable.

### How it works

- `app/synthetic.py` uses `random.Random(SEED)` with a fixed seed. A fixed seed means the same random numbers appear in the same order every time.
- For each day from 2026-10-01 to 2026-10-30, and for each of the 8 services, it creates one record with: date, service, region, requests, errors, p95 latency, and cost.
- Values come from fixed service profiles in `PROFILES`. Weekends have lower traffic. Small noise comes from the seeded random generator.
- One service, `search`, deliberately gets higher errors and latency in the final seven days. This makes the degradation-alert feature visible in the dashboard.
- The generator uses only the Python standard library: `json`, `random`, `math`, `argparse`, `pathlib`.
- `write_dataset()` writes the file with `open("x")`. The `"x"` mode means **create only**. If the file already exists, Python raises `FileExistsError` instead of replacing it. This is how we "never silently overwrite".

### Files involved

- `app/synthetic.py` (new)
- `app/data_loader.py` (imports the generator lazily when the default file is missing)

### How to test it yourself

In the project folder, open a terminal:

```sh
python -c "from app.synthetic import generate; a=generate(); b=generate(); print(len(a), a==b)"
```

Expected: `240 True`.

To see the overwrite protection:

```sh
python -m app.synthetic
```

If `data/service-usage.json` already exists, the command prints an error and exits with code 1. It does not change the file. To regenerate, delete `data/service-usage.json` yourself, then run the command again.

---

## 3. Automatic dataset generation and source labels

### What it is

When the application starts and `data/service-usage.json` is missing, it creates the synthetic file automatically. It then labels the source as synthetic.

### Why we need it

A fresh clone has no dataset, because data files are ignored by Git. Without auto-generation, startup would fail. The label makes sure users know the numbers are demo data, not real traffic.

### How it works

- `load()` in `app/data_loader.py` checks whether the default path is missing.
- If missing, it calls `write_dataset(path)` and marks the report with `synthetic = True` and `source = "synthetic"`.
- If the file exists, it is loaded normally. For the default path, the loader compares the file content with `generate()`. If they match, it is labeled synthetic. If not, it is labeled `"local dataset"`.
- The report gets two extra fields: `synthetic` (true/false) and `source` (text). `/api/data-quality` returns them, and `/api/health` also includes them.
- The browser shows the label in the header ("Synthetic dataset" or "Local dataset") and in the Data quality panel.
- A test file or custom file at another path is never auto-created.

### Files involved

- `app/data_loader.py`
- `app/main.py` (`/api/health`)
- `app/static/dashboard.js` and `app/static/index.html`

### How to test it yourself

1. Delete `data/service-usage.json` (only if you do not need the current copy).
2. Run `python run.py`.
3. Open <http://127.0.0.1:8000/>. The header should say **Synthetic dataset**.
4. Open <http://127.0.0.1:8000/api/health>. You should see `"source":"synthetic","synthetic":true`.
5. Check that a new `data/service-usage.json` now exists.

To test that a custom file is not overwritten: stop the server, edit one number in `data/service-usage.json`, save it, and start the server again. The number must stay changed, and the label becomes **Local dataset** (because the file no longer matches the generator output).

---

## 4. Invalid-record test fixtures

### What it is

Small JSON files in `tests/fixtures/` that contain on-purpose bad records.

### Why we need it

The generated dataset has 240 valid records. We still need to prove that the cleaner catches problems. Keeping bad records in separate fixtures means production-like data stays clean while tests still cover errors.

### How it works

- `tests/fixtures/usage-with-issues.json` contains:
  - one exact duplicate (removed),
  - one label with wrong case, `Ledger` (quarantined, because guessing could misattribute data),
  - two conflicting records for the same service and day (both quarantined),
  - one missing latency value (kept as null, flagged),
  - two invalid costs, one negative and one null (set to null for cost math, flagged).
- `tests/fixtures/usage-malformed.json` contains a record where errors are greater than requests. The cleaner must reject the whole input with an error.

### Files involved

- `tests/fixtures/usage-with-issues.json` (new)
- `tests/fixtures/usage-malformed.json` (new)
- `tests/test_data_loader.py`

### How to test it yourself

```sh
python -m pytest -q tests/test_data_loader.py -k fixture -v
```

Expected: both fixture tests pass. Read the test named `test_issue_fixture_cleaning` to see every expected count.

---

## 5. Tests changed and why

### What changed

Earlier tests read a private assessment dataset and checked facts about it: duplicates, missing days, negative costs, and alerts. That file is not in the repository. The tests now use the synthetic dataset and the fixtures, while keeping the same checks.

### Why

Tests must run on any fresh clone without a private file. We did not delete tests. We changed the expected values to come from the new deterministic dataset and from hand-checked fixtures.

### How it works

- `tests/test_api.py` builds an independent set of expected values from `data/service-usage.json` and compares them with API responses. It also tests missing latency, bad cost, and missing service-days by temporarily replacing the app's rows in memory (`monkeypatch`).
- `tests/test_data_loader.py` keeps the original unit tests and adds tests for generation, overwrite protection, auto-generation, custom files, and fixtures.
- `tests/test_synthetic.py` checks that generated data triggers both `search` alerts.
- `tests/test_static.py` and `tests/test_analytics.py` were kept as they were.

### Files involved

- `tests/test_api.py`
- `tests/test_data_loader.py`
- `tests/test_synthetic.py` (new)
- `tests/test_static.py` (unchanged)
- `tests/test_analytics.py` (unchanged)

### How to test it yourself

```sh
python -m pytest -q
```

Expected: all tests pass (44 at the time of writing).

---

## 6. Version, HOST, and PORT

### What changed

- The FastAPI app version is now `1.0.0` instead of `1.0`.
- `run.py` reads `HOST` and `PORT` environment variables.

### Why

Version `1.0.0` matches the release name. Hosting platforms give the app a port through the `PORT` variable and often need the app to listen on `0.0.0.0` instead of only the local machine address `127.0.0.1`.

### How it works

`run.py` does:

```python
host = os.environ.get("HOST", "127.0.0.1")
port = int(os.environ.get("PORT", "8000"))
uvicorn.run("app.main:app", host=host, port=port)
```

`os.environ.get("PORT", "8000")` returns the environment value if it exists, otherwise `"8000"`. `int(...)` converts the text to a number because Uvicorn needs a number.

### Files involved

- `run.py`
- `app/main.py`

### How to test it yourself

```sh
PORT=8123 python run.py
```

On Windows PowerShell:

```powershell
$env:PORT = "8123"; python run.py
```

Open <http://127.0.0.1:8123/api/health>. Stop with Ctrl+C. Remove the variable or open a new terminal to return to port 8000.

---

## 7. Dashboard data-source label

### What changed

The header used to say "Historical dataset". It now shows "Synthetic dataset" or "Local dataset" after the data-quality request finishes. The quality panel also states that synthetic data is generated locally and does not describe real traffic.

### Why

Users must always know what kind of data they are looking at.

### How it works

- `app/static/index.html` has `<span id="dataset">Dataset</span>`.
- `quality()` in `app/static/dashboard.js` reads the `synthetic` boolean from `/api/data-quality` and sets the label text.
- If the request fails, the label says "Dataset source unavailable".

### How to test it yourself

Run the app, open the dashboard, and look at the top-right header. Open the browser console; there should be no errors. Use `/api/data-quality` in the browser to see `"synthetic": true`.

---

## 8. Security and dependency checks

### Useful ideas

- **Secret scan:** searches code and Git history for words like `password`, `secret`, `token`, `api_key`, and private-key headers. Secrets should never be committed.
- **`.gitignore`:** tells Git to skip files. Here it skips `data/service-usage.json`, `.env`, and `screenshots/`.
- **`pip check`:** confirms installed packages have compatible versions.
- **`pip-audit`:** checks pinned packages against known vulnerability lists.

### How to test it yourself

```sh
git grep -n -I -E "(api[_-]?key|secret|password|token|AKIA|ghp_)" -- . ':!app/static/vendor'
python -m pip check
pip-audit -r requirements.txt
```

`pip-audit` may need installation first: `python -m pip install pip-audit`.

---

## 9. Further reading in this repository

- `README.md` — features, setup, API routes, metric definitions.
- `docs/ARCHITECTURE.md` — how the modules connect.
- `docs/TEST_REPORT.md` — real command outputs from verification.
- `docs/DEPLOYMENT.md` — production start command and environment variables.
- `docs/ROADMAP.md` — planned cloud integrations (not implemented).
