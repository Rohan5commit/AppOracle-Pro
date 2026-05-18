"""Tests for AI simulation helpers."""

from ai_simulations import (
    validate_json_response,
    validate_builds_list,
    resolve_ai_provider,
    derive_market_gaps_from_simulations,
    GrokSimulator,
)


def test_validate_json_response():
    assert validate_json_response({"a": 1, "b": 2}, {"a", "b"})


def test_validate_builds_list():
    builds = [
        {
            "rank": 1,
            "name": "X",
            "category": "Games",
            "revenue_potential": 1e6,
            "success_probability": 0.8,
        }
    ]
    assert validate_builds_list(builds)


def test_derive_market_gaps():
    sims = [{"category": "Games", "status": "ok", "median_growth_pct": 12, "volatility": 5}]
    gaps = derive_market_gaps_from_simulations(sims)
    assert "Games" in gaps


def test_grok_test_connection_mock_mode(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    result = GrokSimulator().test_connection()
    assert result["ok"] is False
