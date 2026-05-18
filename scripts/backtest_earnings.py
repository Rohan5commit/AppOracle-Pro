#!/usr/bin/env python3
"""
Stub backtest script for earnings estimates vs labeled benchmarks.

Place labeled data in data/benchmarks/earnings_labeled.json:
[{"review_count": 50000, "rating": 4.5, "category": "Games", "actual_annual_usd": 1200000}]
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from metrics.estimates import EarningsEstimator

BENCHMARK_PATH = Path(__file__).resolve().parents[1] / "data" / "benchmarks" / "earnings_labeled.json"


def main():
    if not BENCHMARK_PATH.is_file():
        print(f"No benchmark file at {BENCHMARK_PATH}")
        print("Add labeled rows to run MAPE backtest.")
        return 0

    rows = json.loads(BENCHMARK_PATH.read_text())
    errors = []
    for row in rows:
        est = EarningsEstimator.estimate_annual_earnings(
            row["review_count"], row["rating"], row.get("category", "Unknown")
        )
        actual = row["actual_annual_usd"]
        if actual > 0:
            ape = abs(est["annual_earnings"] - actual) / actual
            errors.append(ape)

    if errors:
        mape = sum(errors) / len(errors) * 100
        print(f"MAPE: {mape:.1f}% over {len(errors)} apps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
