"""Deterministic synthetic ServicePulse dataset generator (standard library only)."""

import argparse
import json
import math
import random
from pathlib import Path

from .data_loader import DATA, END, SERVICES, START, calendar

SEED = 20261001

# requests, p95_ms, error_rate_pct, unit_cost_usd, region
PROFILES = {
    "auth-api": (2400, 85.0, 0.40, 0.00022, "us-east"),
    "payments-api": (1200, 160.0, 0.60, 0.00048, "eu-west"),
    "search": (3100, 110.0, 0.35, 0.00018, "us-west"),
    "notifications": (1800, 95.0, 0.50, 0.00015, "ap-south"),
    "reports": (420, 520.0, 1.10, 0.00090, "eu-west"),
    "media-resize": (950, 240.0, 0.80, 0.00035, "us-west"),
    "web-gateway": (5200, 45.0, 0.25, 0.00010, "us-east"),
    "ledger": (780, 140.0, 0.55, 0.00052, "ap-south"),
}

# One service shows a realistic degradation in the last seven days.
DEGRADED_SERVICE = "search"
DEGRADED_ERROR_FACTOR = 2.4
DEGRADED_LATENCY_FACTOR = 1.9


def generate():
    """Return 240 valid records: 8 services times 30 days, always the same output."""
    rng = random.Random(SEED)
    days = calendar(START, END)
    recent_start = len(days) - 7
    records = []
    for index, day in enumerate(days):
        weekend = day.weekday() >= 5
        for service in sorted(SERVICES):
            base_requests, base_latency, error_rate, unit_cost, region = PROFILES[service]
            degraded = service == DEGRADED_SERVICE and index >= recent_start
            weekday_factor = 0.82 if weekend else 1.0
            traffic_noise = rng.uniform(0.92, 1.08)
            requests = max(1, round(base_requests * weekday_factor * traffic_noise))
            rate = error_rate * (DEGRADED_ERROR_FACTOR if degraded else 1.0)
            errors = min(requests, max(0, round(requests * rate / 100)))
            ripple = 1.0 + 0.05 * math.sin(index / 3.0)
            latency_noise = rng.uniform(0.94, 1.06)
            latency = base_latency * ripple * latency_noise
            if degraded:
                latency *= DEGRADED_LATENCY_FACTOR
            p95_ms = round(latency, 1)
            cost_usd = round(requests * unit_cost, 2)
            records.append({
                "date": day.isoformat(),
                "service": service,
                "region": region,
                "requests": requests,
                "errors": errors,
                "p95_ms": p95_ms,
                "cost_usd": cost_usd,
            })
    return records


def is_synthetic_data(raw):
    """Return True if raw equals the deterministic synthetic dataset."""
    return raw == generate()


def write_dataset(path=None):
    """Write the synthetic dataset. Refuse to overwrite an existing file."""
    target = Path(DATA if path is None else path)
    payload = json.dumps(generate(), indent=2) + "\n"
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with target.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
    except FileExistsError:
        raise FileExistsError(f"Refusing to overwrite existing dataset: {target}") from None
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate the deterministic synthetic ServicePulse dataset.")
    parser.add_argument("--output", type=Path, default=DATA,
                        help="Target JSON file. Existing files are never overwritten.")
    args = parser.parse_args(argv)
    try:
        target = write_dataset(args.output)
    except FileExistsError as exc:
        print(f"Error: {exc}")
        return 1
    print(f"Wrote 240 synthetic records to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
