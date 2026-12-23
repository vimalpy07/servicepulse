import asyncio
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import median

import httpx
import pytest

import app.main as main
from app.data_loader import clean
from app.main import app

URL = "/api/dashboard"
SOURCE = Path(__file__).resolve().parents[1] / "data" / "service-usage.json"
# Importing app.main generates the default synthetic dataset when it is missing.
RAW = json.loads(SOURCE.read_text(encoding="utf-8-sig"), parse_float=Decimal)
NAMES = {"auth-api", "payments-api", "search", "notifications",
         "reports", "media-resize", "web-gateway", "ledger"}
DAYS = [(date(2026, 10, 1) + timedelta(days=i)).isoformat() for i in range(30)]
INDEX = {(r["service"], r["date"]): r for r in RAW}


def get(path, **kwargs):
    async def request():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get(path, **kwargs)

    return asyncio.run(request())


def weighted(rows):
    requests = sum(r["requests"] for r in rows)
    if not requests:
        return None
    return float(Decimal(sum(r["errors"] for r in rows)) * 100 / requests)


def expected_kpis(rows):
    costs = [r["cost_usd"] for r in rows if r["cost_usd"] is not None and r["cost_usd"] >= 0]
    rate = weighted(rows)
    return dict(requests=sum(r["requests"] for r in rows) if rows else None,
                errors=sum(r["errors"] for r in rows) if rows else None,
                error_rate_pct=pytest.approx(rate, rel=1e-12) if rate is not None else None,
                cost_usd=float(sum(costs)) if costs else None,
                observations=len(rows), cost_observations=len(costs))


def sample(day, service="ledger", requests=1000, errors=4, latency=100.0, cost=0.1):
    return dict(date=day, service=service, region="west", requests=requests,
                errors=errors, p95_ms=latency, cost_usd=cost)


def test_discovery():
    assert get("/").status_code == 200
    health = get("/api/health").json()
    assert health["status"] == "ok"
    assert health["synthetic"] is True
    assert health["source"] == "synthetic"
    info = get("/api/services").json()
    assert sorted(info["services"]) == sorted(NAMES)
    assert info["available_range"] == dict(start_date=DAYS[0], end_date=DAYS[-1])


def test_dashboard():
    d = get(URL).json()
    assert len(INDEX) == len(RAW) == 240
    assert d["kpis"] == expected_kpis(RAW)
    assert [r["date"] for r in d["trends"]] == DAYS
    assert sorted(r["service"] for r in d["services"]) == sorted(NAMES)
    assert all("p95_ms" not in p for p in d["trends"])

    expected = {}
    for name in NAMES:
        weeks = [[INDEX[name, day] for day in days] for days in (DAYS[-14:-7], DAYS[-7:])]
        traffic = [[r for r in week if r["requests"]] for week in weeks]
        latency = [[r["p95_ms"] for r in week if r["p95_ms"] is not None] for week in weeks]
        for metric, samples, measure in (("error_rate_pct", traffic, weighted),
                                         ("median_daily_p95_ms", latency, median)):
            if any(len(week) < 5 for week in samples):
                continue
            old, new = (float(measure(sample)) for sample in samples)
            if not old or new / old < 1.5:
                continue
            if metric == "error_rate_pct" and new - old < 0.2:
                continue
            expected[name, metric] = (old, new)
    assert expected, "The synthetic fixture must exercise degradation detection"
    assert len(d["insights"]) == len(expected)
    actual = {(a["service"], a["metric"]): (a["previous"], a["recent"]) for a in d["insights"]}
    assert actual.keys() == expected.keys()
    for key, values in expected.items():
        assert actual[key] == pytest.approx(values, rel=1e-12)


def test_quality():
    q = get("/api/data-quality").json()
    assert q["raw_count"] == len(RAW) == 240
    assert q["accepted_count"] == 240
    assert q["duplicates_removed"] == 0
    assert q["quarantined_count"] == 0
    assert q["missing_latency_count"] == 0
    assert q["invalid_cost_count"] == 0
    assert q["missing_service_dates"] == []
    assert q["issues"] == []
    assert q["synthetic"] is True
    assert q["source"] == "synthetic"


@pytest.mark.parametrize("day,raw,field", [
    ("2026-10-01", sample("2026-10-01", latency=None), "p95_ms"),
    ("2026-10-02", sample("2026-10-02", cost=-5.0), "cost_usd"),
    ("2026-10-03", None, "requests"),
])
def test_daily(monkeypatch, day, raw, field):
    rows = clean([raw])[0] if raw else []
    monkeypatch.setattr(main, "rows", rows)
    d = get(URL, params=dict(service="ledger", start_date=day, end_date=day)).json()
    assert [s["service"] for s in d["services"]] == ["ledger"]
    assert [r["date"] for r in d["trends"]] == [day]
    assert d["kpis"] == expected_kpis(rows)
    assert d["trends"][0][field] is None
    assert not d["insights"]


@pytest.mark.parametrize("query", [f"service={sorted(NAMES)[0].upper()}", "start_date=20261001",
    "end_date=2026-02-30", "start_date=2026-10-14&end_date=2026-10-12"])
def test_invalid(query):
    assert get(URL + "?" + query).status_code == 422


def test_outside():
    d = get(URL + "?start_date=2027-01-01&end_date=2027-01-02").json()
    assert not d["trends"] and d["kpis"]["cost_usd"] is None


def test_first_calendar_day_returns_empty_dashboard():
    response = get(URL, params={"end_date": "0001-01-01"})
    assert response.status_code == 200
    assert response.json()["trends"] == response.json()["insights"] == []


def test_comparison_requires_enough_days_in_each_window(monkeypatch):
    window = DAYS[:12]
    missing_day, recent_end = window[0], window[-1]
    raw = [sample(day, "payments-api") for day in window]
    # ledger misses the first day of the 12-day selection, so its older
    # comparison window has only four usable days.
    raw += [sample(day, "ledger") for day in window[1:]]
    rows, _ = clean(raw)
    monkeypatch.setattr(main, "rows", rows)
    result = get(URL, params={"start_date": missing_day, "end_date": recent_end}).json()
    by_name = {s["service"]: s for s in result["services"]}
    assert by_name["ledger"]["observations"] == 11
    assert not by_name["ledger"]["comparison_available"]
    assert by_name["payments-api"]["comparison_available"]
    assert any(s["comparison_available"] for s in result["services"])
