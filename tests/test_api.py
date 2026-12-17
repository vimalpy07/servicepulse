import asyncio
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import median

import httpx
import pytest

from app.main import app

URL = "/api/dashboard"
SOURCE = Path(__file__).resolve().parents[1] / "data" / "service-usage.json"
RAW = json.loads(SOURCE.read_text(encoding="utf-8-sig"), parse_float=Decimal)
# Independent snapshot oracle. Only exact, lower-case canonical labels count.
NAMES = {"auth-api", "payments-api", "search", "notifications",
         "reports", "media-resize", "web-gateway", "ledger"}
DAYS = [(date(2026, 10, 1) + timedelta(days=i)).isoformat() for i in range(30)]
CANONICAL = [r for r in RAW if r["service"] in NAMES]
UNIQUE = [r for i, r in enumerate(CANONICAL) if r not in CANONICAL[:i]]
INDEX = {(r["service"], r["date"]): r for r in UNIQUE}
GAPS = [(s, day) for s in sorted(NAMES) for day in DAYS if (s, day) not in INDEX]
LATENCY_GAPS = [key for key, r in INDEX.items() if r["p95_ms"] is None]
BAD_COSTS = [key for key, r in INDEX.items() if r["cost_usd"] is None or r["cost_usd"] < 0]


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


def test_discovery():
    assert get("/").status_code == 200
    assert get("/api/health").json()["status"] == "ok"
    info = get("/api/services").json()
    assert sorted(info["services"]) == sorted(NAMES)
    assert info["available_range"] == dict(start_date=DAYS[0], end_date=DAYS[-1])


def test_dashboard():
    d = get(URL).json()
    assert len(INDEX) == len(UNIQUE)
    assert d["kpis"] == expected_kpis(UNIQUE)
    assert [r["date"] for r in d["trends"]] == DAYS
    assert sorted(r["service"] for r in d["services"]) == sorted(NAMES)
    assert all("p95_ms" not in p for p in d["trends"])

    expected = {}
    for name in NAMES:
        weeks = [[INDEX[name, day] for day in days if (name, day) in INDEX]
                 for days in (DAYS[-14:-7], DAYS[-7:])]
        traffic = [[r for r in week if r["requests"]] for week in weeks]
        latency = [[r["p95_ms"] for r in week if r["p95_ms"] is not None] for week in weeks]
        for metric, samples, measure in (("error_rate_pct", traffic, weighted),
                                         ("median_daily_p95_ms", latency, median)):
            if any(len(week) < 5 for week in samples):
                continue
            old, new = map(measure, samples)
            if not old or new / old < 1.5:
                continue
            if metric == "error_rate_pct" and new - old < 0.2:
                continue
            expected[name, metric] = (old, new)
    assert expected, "This assessment fixture must exercise degradation detection"
    assert len(d["insights"]) == len(expected)
    actual = {(a["service"], a["metric"]): (a["previous"], a["recent"]) for a in d["insights"]}
    assert actual.keys() == expected.keys()
    for key, values in expected.items():
        assert actual[key] == pytest.approx(values, rel=1e-12)


def test_quality():
    q = get("/api/data-quality").json()
    assert q["raw_count"] == len(RAW)
    assert q["accepted_count"] == len(UNIQUE)
    assert q["duplicates_removed"] == len(CANONICAL) - len(UNIQUE)
    assert q["quarantined_count"] == len(RAW) - len(CANONICAL)
    assert q["missing_latency_count"] == len(LATENCY_GAPS)
    assert q["invalid_cost_count"] == len(BAD_COSTS)
    assert sorted((r["service"], r["date"]) for r in q["missing_service_dates"]) == GAPS


@pytest.mark.parametrize("key,field", [
    *((key, "cost_usd") for key in BAD_COSTS),
    *((key, "p95_ms") for key in LATENCY_GAPS),
    *((key, "requests") for key in GAPS),
])
def test_daily(key, field):
    service, day = key
    d = get(URL, params=dict(service=service, start_date=day, end_date=day)).json()
    assert [s["service"] for s in d["services"]] == [service]
    assert [r["date"] for r in d["trends"]] == [day]
    assert d["kpis"] == expected_kpis([INDEX[key]] if key in INDEX else [])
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


def test_comparison_requires_enough_days_in_each_window():
    # Place the missing day at the start of a five-day partial baseline.
    service, start = GAPS[0]
    window = DAYS[DAYS.index(start):][:12]
    assert len(window) == 12
    result = get(URL, params={"start_date": start, "end_date": window[-1]}).json()
    by_name = {s["service"]: s for s in result["services"]}
    available = [INDEX[service, day] for day in window if (service, day) in INDEX]
    assert by_name[service]["observations"] == len(available)
    assert not by_name[service]["comparison_available"]
    assert any(s["comparison_available"] for s in result["services"])
    assert by_name["payments-api"]["comparison_available"]
