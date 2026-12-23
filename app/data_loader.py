import json
from collections import defaultdict
from datetime import date, timedelta
from math import isfinite
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "service-usage.json"
SERVICES = ("auth-api", "payments-api", "search", "notifications", "reports",
            "media-resize", "web-gateway", "ledger")
START, END = date(2026, 10, 1), date(2026, 10, 30)
FIELDS = set("date service region requests errors p95_ms cost_usd".split())


def calendar(start, end):
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def parse_date(value):
    day = date.fromisoformat(value)
    if day.isoformat() != value:
        raise ValueError("Expected YYYY-MM-DD")
    return day


def validate(row):
    if not isinstance(row, dict) or not FIELDS <= row.keys():
        raise ValueError("Missing required fields")
    day = parse_date(row["date"])
    if not START <= day <= END:
        raise ValueError("Date outside assessment period")
    for key in ("service", "region"):
        if not isinstance(row[key], str) or not row[key].strip():
            raise ValueError(f"Invalid {key}")
    for key in ("requests", "errors"):
        if type(row[key]) is not int or row[key] < 0:
            raise ValueError(f"Invalid {key}")
    if row["errors"] > row["requests"]:
        raise ValueError("Errors exceed requests")
    for key in ("p95_ms", "cost_usd"):
        value = row[key]
        if value is not None and (type(value) not in (float, int) or not isfinite(value)):
            raise ValueError(f"Invalid {key}")
    if row["p95_ms"] is not None and row["p95_ms"] < 0:
        raise ValueError("Negative latency")
    return day


def clean(raw):
    if not isinstance(raw, list) or not raw:
        raise ValueError("Expected a nonempty JSON array")
    groups = defaultdict(list)
    issues, rows = [], []

    def flag(i, item, scope, reason, action):
        issues.append(dict(record=i, date=item["date"], service=item["service"],
                           scope=scope, reason=reason, action=action))

    for i, item in enumerate(raw, 1):
        try:
            day = validate(item)
        except (ValueError, TypeError, OverflowError) as exc:
            raise ValueError(f"Invalid record {i}: {exc}") from exc
        if item["service"] not in SERVICES:
            flag(i, item, "row", "Unexpected service label, identity uncertain", "quarantined")
            continue
        group = groups[day, item["service"]]
        if any(item == other for _, other in group):
            flag(i, item, "row", "Exact duplicate", "removed")
        else:
            group.append((i, item))

    for (day, service), group in sorted(groups.items()):
        if len(group) > 1:
            for i, item in group:
                flag(i, item, "row", "Conflicting daily observations", "quarantined")
            continue
        i, item = group[0]
        row = {**item, "date": day}
        if row["cost_usd"] is None or row["cost_usd"] < 0:
            flag(i, item, "cost_usd", "Missing or negative cost", "excluded from cost")
            row["cost_usd"] = None
        if row["p95_ms"] is None:
            flag(i, item, "p95_ms", "Missing latency", "excluded from latency")
        rows.append(row)

    observed = {(r["date"], r["service"]) for r in rows}
    missing = [dict(date=d, service=s) for d in calendar(START, END)
               for s in SERVICES if (d, s) not in observed]
    report = dict(raw_count=len(raw), accepted_count=len(rows),
                  duplicates_removed=sum(x["action"] == "removed" for x in issues),
                  quarantined_count=sum(x["action"] == "quarantined" for x in issues),
                  missing_latency_count=sum(x["scope"] == "p95_ms" for x in issues),
                  invalid_cost_count=sum(x["scope"] == "cost_usd" for x in issues),
                  missing_service_dates=missing, issues=issues)
    return rows, report


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON property")
    return obj


def load(path=None):
    path = DATA if path is None else Path(path)
    auto_generated = False
    if path == DATA and not path.exists():
        try:
            from .synthetic import write_dataset
            write_dataset(path)
            auto_generated = True
        except OSError as exc:
            raise RuntimeError(f"Cannot load {path.name}: {exc}") from exc
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        rows, report = clean(raw)
    except (ValueError, OSError) as exc:
        raise RuntimeError(f"Cannot load {path.name}: {exc}") from exc
    is_synthetic = auto_generated
    if path == DATA and not auto_generated:
        from .synthetic import is_synthetic_data
        is_synthetic = is_synthetic_data(raw)
    report["synthetic"] = is_synthetic
    report["source"] = "synthetic" if is_synthetic else "local dataset"
    return rows, report
