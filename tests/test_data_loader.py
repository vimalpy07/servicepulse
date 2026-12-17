import json
from datetime import date
from pathlib import Path

import pytest

from app.data_loader import clean, load

ROW = dict(date="2026-10-02", service="ledger", region="west", requests=100,
           errors=1, cost_usd=1.25, p95_ms=50)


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


def test_supplied_identity():
    path = Path(__file__).resolve().parents[1] / "data" / "service-usage.json"
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    rows, report = load()
    actual = {(r["service"], r["date"].isoformat()): r for r in rows}
    assert len(actual) == len(rows)

    # Match labels exactly. A case variant must never replace its canonical peer.
    canonical = [r for r in raw if r["service"].islower()]
    ambiguous = [r for r in raw if not r["service"].islower()]
    duplicates = [r for i, r in enumerate(canonical) if r in canonical[:i]]
    assert ambiguous and duplicates
    assert report["duplicates_removed"] == len(duplicates)
    assert [raw[i["record"] - 1] for i in report["issues"]
            if i["action"] == "quarantined"] == ambiguous
    for r in ambiguous:
        key = (r["service"].lower(), r["date"])
        assert key in actual
        assert (r["service"], r["date"]) not in actual

    assert set(actual) == {(r["service"], r["date"]) for r in canonical}
    assert any(r["p95_ms"] is None for r in canonical)
    assert any(r["cost_usd"] is not None and r["cost_usd"] < 0 for r in canonical)
    for r in canonical:
        cost = r["cost_usd"]
        expected = dict(r, date=date.fromisoformat(r["date"]),
                        cost_usd=cost if cost is not None and cost >= 0 else None)
        assert actual[r["service"], r["date"]] == expected

    missing = {(r["service"], r["date"].isoformat()) for r in report["missing_service_dates"]}
    calendar = {(s, day) for s in {r["service"] for r in canonical}
                for day in {r["date"] for r in canonical}}
    assert missing and missing == calendar - set(actual)
