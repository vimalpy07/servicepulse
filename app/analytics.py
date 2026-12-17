from datetime import timedelta
from decimal import Decimal
from fractions import Fraction
from statistics import median

from .data_loader import SERVICES, START, END, calendar

BOUNDS = dict(start_date=START, end_date=END)


def rate(rows):
    requests = sum(r["requests"] for r in rows)
    return Fraction(100 * sum(r["errors"] for r in rows), requests) if requests else None


def kpis(rows):
    costs = [Decimal(str(r["cost_usd"])) for r in rows if r["cost_usd"] is not None]
    weighted = rate(rows)
    return dict(observations=len(rows), cost_observations=len(costs),
                requests=sum(r["requests"] for r in rows) if rows else None,
                errors=sum(r["errors"] for r in rows) if rows else None,
                error_rate_pct=float(weighted) if weighted is not None else None,
                cost_usd=float(sum(costs)) if costs else None)


def latencies(rows):
    return [r["p95_ms"] for r in rows if r["p95_ms"] is not None]


def detect(service, rows, end):
    return compare_windows(service, rows, end)[0]


def compare_windows(service, rows, end):
    """Report whether any metric could be compared, even if none triggered."""
    if not rows:
        return [], False
    available = False
    windows = []
    dates = {}
    for name, offset in (("previous", 13), ("recent", 6)):
        first = end - timedelta(days=offset)
        last = first + timedelta(days=6)
        dates[name] = dict(start_date=first, end_date=last)
        windows.append([r for r in rows if first <= r["date"] <= last])

    alerts = []
    for metric in ("error_rate_pct", "median_daily_p95_ms"):
        errors = metric == "error_rate_pct"
        samples = ([[r for r in w if r["requests"]] for w in windows] if errors
                   else [latencies(w) for w in windows])
        if min(map(len, samples)) < 5:
            continue
        previous, recent = map(rate if errors else median, samples)
        change = recent - previous
        if previous == 0:
            continue
        available = True
        if 2 * change < previous or (errors and change < Fraction(1, 5)):
            continue
        label, unit, suggestion = (
            ("Weighted error rate", "%", "Review failing endpoints, status codes and deployment logs.")
            if errors else
            ("Median daily p95 latency", " ms", "Inspect slow traces, dependency timings and load."))
        alerts.append(dict(service=service, metric=metric, previous=float(previous),
                           recent=float(recent), relative_change_pct=float(100 * change / previous),
                           absolute_change=float(change), comparison_dates=dates,
                           explanation=f"{service}: {label} rose from {float(previous):.3f}{unit} "
                                       f"to {float(recent):.3f}{unit} across the two weeks.",
                           suggested_investigation=suggestion))
    return alerts, available


def coverage(rows, expected):
    return dict(expected_observations=expected, observations=len(rows),
                coverage_pct=100 * len(rows) / expected if expected else None,
                cost_observations=sum(r["cost_usd"] is not None for r in rows),
                latency_observations=len(latencies(rows)))


def dashboard(rows, service=None, start=START, end=END):
    names = [service] if service else SERVICES
    days = calendar(max(start, START), min(end, END))
    selected = [r for r in rows if r["service"] in names and start <= r["date"] <= end]
    summaries, insights, trends = [], [], []
    for name in names:
        group = [r for r in selected if r["service"] == name]
        values = latencies(group)
        alerts, available = compare_windows(name, group, end)
        insights.extend(alerts)
        summaries.append({**kpis(group), **coverage(group, len(days)), "service": name,
                          "regions": sorted({r["region"] for r in group}),
                          "median_daily_p95_ms": median(values) if values else None,
                          "comparison_available": available,
                          "degradation_metrics": [a["metric"] for a in alerts]})
    for day in days:
        group = [r for r in selected if r["date"] == day]
        point = dict(date=day, **kpis(group))
        if service:
            point["p95_ms"] = group[0]["p95_ms"] if group else None
        trends.append(point)
    return dict(filters=dict(service=service, start_date=start, end_date=end),
                available_range=BOUNDS, kpis=kpis(selected), services=summaries,
                trends=trends, insights=insights, coverage=coverage(selected, len(days)*len(names)))
