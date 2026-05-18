"""Tests for Apple chart provider parsing."""

import json
from pathlib import Path

from data.providers.apple_charts import AppleChartProvider


FIXTURE = Path(__file__).parent / "fixtures" / "apple_chart_sample.json"


def test_apple_chart_parse_entries():
    raw = json.loads(FIXTURE.read_text())
    provider = AppleChartProvider()
    entries = provider.parse_entries({"raw": raw, "error": None})
    assert len(entries) == 2
    assert entries[0].review_count > 0
    assert entries[0].rating > 0
    assert entries[0].current_rank == 1
    assert entries[0].bundle_id == "com.sample.one"
