# Changelog

All notable changes to ServicePulse are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) ideas, and versions follow semantic versioning.

## [1.0.0] - 2026-12-23

### Added

- Deterministic synthetic dataset generator in `app/synthetic.py` using only the Python standard library.
- Generator output: 240 valid synthetic records (8 services × 30 days) with a realistic degradation pattern for `search` in the final seven days.
- Safe dataset writer: creates `data/service-usage.json` only when missing and refuses to overwrite existing files.
- Automatic synthetic data generation at startup when the default dataset file is missing.
- Synthetic/local data source labeling in `/api/health`, `/api/data-quality`, and the dashboard header and quality panel.
- Separate synthetic invalid-record fixtures in `tests/fixtures/` for validation testing.
- Tests for deterministic generation, overwrite protection, auto-generation, custom dataset handling, fixtures, missing data, and synthetic analytics.
- Project documentation: `AGENTS.md`, `LEARNING.md`, `CHANGELOG.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/PROJECT_STATE.md`, `docs/TEST_REPORT.md`, and `docs/DEPLOYMENT.md`.

### Changed

- Application version set to `1.0.0`.
- `run.py` reads `HOST` and `PORT` environment variables; defaults remain `127.0.0.1` and `8000`.
- Dataset-dependent tests now use the generated synthetic dataset and independent expected-value calculations instead of a private assessment dataset.
- `README.md` rewritten for a portfolio audience with synthetic data disclosure, setup, API, metrics, limitations, and future vision.
- Removed the unused `cache_dir` option from `pytest.ini`.

### Security

- Verified that no secrets, credentials, or proprietary data are tracked or present in Git history.
- Confirmed that generated datasets and working screenshot captures remain ignored; curated synthetic screenshots are stored in `docs/images/`.
- Audited dependencies with `pip-audit`: no known vulnerabilities found.

## [Initial]

- Initial FastAPI backend, data loader, analytics, responsive dashboard, local Chart.js/Swagger UI assets, and test suite.
