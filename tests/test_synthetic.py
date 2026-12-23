from app import synthetic
from app.analytics import dashboard
from app.data_loader import clean


def test_generated_data_demonstrates_degradation():
    rows, _ = clean(synthetic.generate())
    result = dashboard(rows)
    alerted = {(a["service"], a["metric"]) for a in result["insights"]}
    assert ("search", "error_rate_pct") in alerted
    assert ("search", "median_daily_p95_ms") in alerted
