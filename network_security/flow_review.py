"""Analyse a synthetic flow summary locally. No network access or packet capture."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path


def analyse(rows, limit_bytes_per_s=12000):
    if not math.isfinite(limit_bytes_per_s) or limit_bytes_per_s <= 0:
        raise ValueError("Rate limit must be finite and positive")
    totals = defaultdict(int)
    alerts = []
    for row in rows:
        t, seconds = float(row["time_s"]), float(row["duration_s"])
        count = int(row["bytes"])
        if not all(map(math.isfinite, (t, seconds))) or t < 0 or seconds <= 0 or count < 0:
            raise ValueError("Invalid flow time, duration or byte count")
        totals[row["service"]] += count
        if count / seconds > limit_bytes_per_s:
            alerts.append({"time_s": t, "service": row["service"], "bytes_per_s": count / seconds})
    return {"bytes_by_service": dict(totals), "high_rate_windows": alerts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--threshold", type=float, default=12000)
    args = parser.parse_args()
    try:
        with args.csv.open(newline="", encoding="utf-8") as stream:
            print(json.dumps(analyse(csv.DictReader(stream), args.threshold), indent=2))
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, f"Input error: {error}\n")
