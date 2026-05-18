"""Tests for unified earnings estimation."""

import pytest
from metrics.estimates import EarningsEstimator, reviews_to_downloads, MODEL_VERSION


def test_reviews_to_downloads_default_rate():
    assert reviews_to_downloads(1000) == 50000


def test_higher_rating_higher_earnings():
    low = EarningsEstimator.estimate_annual_earnings(5000, 3.0, "Games")
    high = EarningsEstimator.estimate_annual_earnings(5000, 4.8, "Games")
    assert high["annual_earnings"] > low["annual_earnings"]


def test_percentile_bands_ordering():
    result = EarningsEstimator.estimate_annual_earnings(50000, 4.5, "Finance")
    assert result["earnings_p10"] <= result["earnings_p50"] <= result["earnings_p90"]


def test_model_version_present():
    result = EarningsEstimator.estimate_annual_earnings(100, 4.0, "Unknown")
    assert result["model_version"] == MODEL_VERSION
