import json
from datetime import date
from pathlib import Path

import pytest

from app import data_loader as loader
from app import synthetic
from app.data_loader import FIELDS, SERVICES, START, END, calendar, clean, load

ROW = dict(date="2026-10-02", service="ledger", region="west", requests=100,
           errors=1, cost_usd=1.25, p95_ms=50)
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_order_duplicates_and_field_exclusions():
    first = dict(ROW, date="2026-10-01", cost_usd=-1, p95_ms=None)
    rows, report = clean([ROW, first, ROW.copy()])
    assert report["duplicates_removed"] == 1
    assert rows == [dict(first, date=date(2026, 10, 1), cost_usd=None),
                    dict(ROW, date=date(2026, 10, 2))]
    assert first["cost_usd"] == -1


def test_conflicts_and_unexpected_service():
    rows, report = clean([ROW, dict(ROW, errors=2), dict(ROW, service="Ledger")])
    assert not rows and report["quarantined_count"] == 3
    assert dict(date=date(2026, 10, 2), service="ledger") in report["missing_service_dates"]


@pytest.mark.parametrize("patch", [dict(errors=101), dict(errors=-1), dict(requests=True),
    dict(requests=1.2), dict(service=" "), dict(region=""), dict(date="2026-10-32"),
    dict(p95_ms=-1), dict(p95_ms=float("nan")), dict(cost_usd=float("inf"))])
def test_bad_record(patch):
    with pytest.raises(ValueError, match="record 1"):
        clean([ROW | patch])


def test_input_failures(tmp_path):
    path = tmp_path / "usage.json"
    for content in (None, "{", "[{}]", "[]"):
        if content is not None:
            path.write_text(content)
        with pytest.raises(RuntimeError, match="usage.json"):
            load(path)


def test_generated_dataset_is_deterministic_and_valid():
    first = synthetic.generate()
    second = synthetic.generate()
    assert first == second
    assert len(first) == 240
    assert all(set(r) == FIELDS for r in first)
    assert {r["service"] for r in first} == set(SERVICES)
    assert {r["date"] for r in first} == {d.isoformat() for d in calendar(START, END)}
    assert len({(r["service"], r["date"]) for r in first}) == 240
    for r in first:
        assert type(r["requests"]) is int and r["requests"] > 0
        assert type(r["errors"]) is int and 0 <= r["errors"] <= r["requests"]
        assert isinstance(r["p95_ms"], (int, float)) and r["p95_ms"] > 0
        assert isinstance(r["cost_usd"], (int, float)) and r["cost_usd"] > 0

    rows, report = clean(first)
    assert len(rows) == 240
    assert report["raw_count"] == 240
    assert report["accepted_count"] == 240
    assert report["duplicates_removed"] == 0
    assert report["quarantined_count"] == 0
    assert report["missing_latency_count"] == 0
    assert report["invalid_cost_count"] == 0
    assert report["missing_service_dates"] == []
    assert report["issues"] == []


def test_write_dataset_refuses_overwrite(tmp_path):
    target = tmp_path / "nested" / "service-usage.json"
    written = synthetic.write_dataset(target)
    assert written == target
    original = target.read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        synthetic.write_dataset(target)
    assert target.read_text(encoding="utf-8") == original


def test_missing_default_dataset_is_generated(tmp_path, monkeypatch):
    target = tmp_path / "data" / "service-usage.json"
    monkeypatch.setattr(loader, "DATA", target)
    rows, report = load()
    assert target.exists()
    assert len(rows) == 240
    assert report["synthetic"] is True
    assert report["source"] == "synthetic"
    original = target.read_text(encoding="utf-8")

    rows_again, report_again = load()
    assert len(rows_again) == 240
    assert report_again["synthetic"] is True
    assert target.read_text(encoding="utf-8") == original


def test_existing_custom_dataset_is_not_overwritten(tmp_path, monkeypatch):
    target = tmp_path / "service-usage.json"
    custom = [dict(ROW, date="2026-10-01", cost_usd=2.0, p95_ms=75.0)]
    target.write_text(json.dumps(custom), encoding="utf-8")
    monkeypatch.setattr(loader, "DATA", target)
    rows, report = load()
    assert json.loads(target.read_text(encoding="utf-8")) == custom
    assert len(rows) == 1
    assert report["synthetic"] is False
    assert report["source"] == "local dataset"


def test_default_dataset_is_synthetic():
    rows, report = load()
    assert len(rows) == 240
    assert report["synthetic"] is True
    assert report["source"] == "synthetic"
    assert report["raw_count"] == report["accepted_count"] == 240


def test_issue_fixture_cleaning():
    raw = json.loads((FIXTURES / "usage-with-issues.json").read_text(encoding="utf-8"))
    rows, report = clean(raw)
    assert report["raw_count"] == 7
    assert report["accepted_count"] == 3
    assert report["duplicates_removed"] == 1
    assert report["quarantined_count"] == 3
    assert report["missing_latency_count"] == 1
    assert report["invalid_cost_count"] == 2
    assert len(report["issues"]) == 7
    assert [(r["service"], r["date"].isoformat(), r["p95_ms"], r["cost_usd"]) for r in rows] == [
        ("ledger", "2026-10-01", 120.0, 1.5),
        ("search", "2026-10-03", None, None),
        ("search", "2026-10-04", 90.0, None),
    ]
    missing = {(m["service"], m["date"]) for m in report["missing_service_dates"]}
    assert len(missing) == 237
    assert ("ledger", date(2026, 10, 2)) in missing
    assert ("ledger", date(2026, 10, 1)) not in missing


def test_malformed_fixture_is_rejected():
    path = FIXTURES / "usage-malformed.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="record 1"):
        clean(raw)
    with pytest.raises(RuntimeError, match="usage-malformed.json"):
        load(path)
