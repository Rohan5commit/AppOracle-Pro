"""
Utility Functions for AppOracle Pro

Re-exports metrics core and provides formatting / analytics helpers.
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime, date, timedelta
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from metrics.estimates import EarningsEstimator, MODEL_VERSION
from metrics.estimates import (
    reviews_to_downloads,
    estimate_downloads_from_reviews,
    revenue_per_download,
    total_downloads_estimate_for_apps,
)

logger = logging.getLogger(__name__)

__all__ = [
    "EarningsEstimator",
    "MetricsCalculator",
    "DataFormatter",
    "safe_sort_values",
    "safe_nlargest",
    "MODEL_VERSION",
    "reviews_to_downloads",
    "total_downloads_estimate_for_apps",
]


def safe_sort_values(df: pd.DataFrame, by: str, ascending: bool = True) -> pd.DataFrame:
    if df.empty or by not in df.columns:
        return df
    return df.sort_values(by, ascending=ascending)


def safe_nlargest(df: pd.DataFrame, n: int, columns: str) -> pd.DataFrame:
    if df.empty or columns not in df.columns:
        return df
    return df.nlargest(n, columns)


class MetricsCalculator:
    """Advanced metrics and analysis calculations"""

    @staticmethod
    def calculate_growth_rate(
        current_value: float,
        previous_value: float,
        days: int = 1,
    ) -> float:
        if previous_value == 0:
            return 0.0
        growth = ((current_value - previous_value) / previous_value) * 100
        return round(growth, 2)

    @staticmethod
    def calculate_trend_score(
        values: List[float],
        weights: Optional[List[float]] = None,
    ) -> float:
        if len(values) < 2:
            return 0.0
        if weights is None:
            weights = [2 ** i for i in range(len(values))]
        total_weight = sum(weights)
        weights = [w / total_weight for w in weights]
        trend = 0.0
        for i in range(1, len(values)):
            change = values[i] - values[i - 1]
            trend += change * weights[i]
        max_change = max(abs(v) for v in values) if values else 1
        if max_change > 0:
            trend = (trend / max_change) * 100
        return round(trend, 2)

    @staticmethod
    def calculate_popularity_index(
        rating: float,
        review_count: int,
        rank: Optional[int] = None,
    ) -> float:
        rating = float(rating or 0.0)
        review_count = int(review_count or 0)
        rating_score = (rating / 5.0) * 25
        review_score = min(50, 10 + (10 * (1 + np.log10(max(1, review_count)) / 6)))
        rank_score = 0
        if rank is not None and rank > 0:
            rank_score = max(0, 25 - (rank / 100))
        return round(min(100, rating_score + review_score + rank_score), 2)


class DataFormatter:
    @staticmethod
    def format_currency(amount: float, symbol: str = "$") -> str:
        if amount >= 1_000_000:
            return f"{symbol}{amount / 1_000_000:.2f}M"
        if amount >= 1_000:
            return f"{symbol}{amount / 1_000:.2f}K"
        return f"{symbol}{amount:.2f}"

    @staticmethod
    def format_large_number(num: int) -> str:
        if num >= 1_000_000_000:
            return f"{num / 1_000_000_000:.2f}B"
        if num >= 1_000_000:
            return f"{num / 1_000_000:.2f}M"
        if num >= 1_000:
            return f"{num / 1_000:.2f}K"
        return str(num)

    @staticmethod
    def format_percentage(value: float, decimals: int = 1) -> str:
        return f"{value:.{decimals}f}%"

    @staticmethod
    def format_rating(rating: float) -> str:
        stars = "★" * int(rating) + "☆" * (5 - int(rating))
        return f"{stars} {rating:.1f}"
