from datetime import date

from app.analytics import dashboard, detect, kpis


def sample(day, requests=1000, errors=4, latency=100, cost=0.1):
    return dict(date=date(2026, 10, day), service="ledger", region="west",
                requests=requests, errors=errors, p95_ms=latency, cost_usd=cost)


def test_weighting_median_and_cost():
    rows = [sample(1, 10, 1, None), sample(2, 90, 1, 200, 0.2), sample(3, 0, 0, 100, None)]
    summary = dashboard(rows, "ledger")["services"][0]
    assert summary["error_rate_pct"] == 2
    assert summary["median_daily_p95_ms"] == 150
    assert summary["cost_usd"] == 0.3


def test_zero_and_absent():
    result = kpis([sample(1, 0, 0, cost=None)])
    assert result["error_rate_pct"] is result["cost_usd"] is None
    assert result["requests"] == 0
    assert kpis([])["requests"] is None


def test_calendar_thresholds_and_filters():
    rows = [sample(i) for i in range(1, 8)] + [sample(i, errors=6, latency=150) for i in range(8, 15)]
    rows.append(dict(sample(14), service="search"))
    d = dashboard(rows, "ledger", date(2026, 10, 3), date(2026, 10, 14))
    assert len(d["insights"]) == 2 and d["kpis"]["requests"] == 12000
    assert not dashboard(rows, "ledger", date(2026, 10, 4), date(2026, 10, 14))["insights"]


def test_stable_zero_baseline_and_sparse_metric():
    rows = [sample(i) for i in range(1, 15)]
    end = rows[-1]["date"]
    assert not detect("ledger", rows, end)
    for r in rows[:7]:
        r.update(errors=0, p95_ms=0)
    assert not detect("ledger", rows, end)
    for i, r in enumerate(rows[:7]):
        r.update(errors=1, p95_ms=None if i < 3 else 20)
    assert [a["metric"] for a in detect("ledger", rows, end)] == ["error_rate_pct"]
    for r in rows[7:]:
        r["errors"] = 2
    assert not detect("ledger", rows, end)
