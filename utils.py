"""
Utility Functions for AppOracle Pro

Provides business logic for:
- Earnings estimation
- Metrics calculations
- Trend analysis
- Data formatting

References: models.py
"""

import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime, date, timedelta
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

__all__ = [
    "EarningsEstimator",
    "MetricsCalculator",
    "DataFormatter",
    "safe_sort_values",
    "safe_nlargest",
]


def safe_sort_values(df: pd.DataFrame, by: str, ascending: bool = True) -> pd.DataFrame:
    """Sort DataFrame without raising when empty or column missing."""
    if df.empty or by not in df.columns:
        return df
    return df.sort_values(by, ascending=ascending)


def safe_nlargest(df: pd.DataFrame, n: int, columns: str) -> pd.DataFrame:
    """Return top rows without raising when empty or column missing."""
    if df.empty or columns not in df.columns:
        return df
    return df.nlargest(n, columns)


class EarningsEstimator:
    """
    Estimates app earnings and revenue metrics.

    Based on industry research and publicly available data:
    - Average revenue per download varies by category
    - Freemium apps have lower direct revenue but higher engagement
    - Premium apps have higher revenue per download
    - Regional variations affect pricing and revenue
    """

    # Average revenue per download (USD) by category
    REVENUE_PER_DOWNLOAD_BY_CATEGORY = {
        "Games": 0.50,
        "Entertainment": 0.35,
        "Productivity": 1.20,
        "Business": 2.00,
        "Education": 0.80,
        "Health & Fitness": 0.60,
        "Lifestyle": 0.45,
        "Finance": 1.50,
        "Social": 0.30,
        "Music": 0.40,
        "Utilities": 0.55,
        "Weather": 0.25,
        "News": 0.20,
        "Travel": 0.75,
        "Shopping": 0.40,
        "Sports": 0.35,
        "Reference": 0.90,
        "Navigation": 1.10,
        "Medical": 2.50,
        "Unknown": 0.50
    }

    # Multipliers based on rating
    RATING_MULTIPLIERS = {
        5.0: 1.30,  # 5 stars: +30% premium
        4.5: 1.20,  # 4.5 stars: +20% premium
        4.0: 1.10,  # 4 stars: +10% premium
        3.5: 1.00,  # 3.5 stars: baseline
        3.0: 0.90,  # 3 stars: -10% discount
        2.5: 0.80,  # 2.5 stars: -20% discount
        2.0: 0.70,  # 2 stars: -30% discount
        0.0: 0.50   # No rating: -50% discount
    }

    # Market saturation multipliers by review count
    MARKET_SATURATION_MULTIPLIERS = {
        1000000: 0.80,        # 1M+ reviews: 20% reduction
        500000: 0.85,         # 500K+ reviews: 15% reduction
        100000: 0.90,         # 100K+ reviews: 10% reduction
        10000: 0.95,          # 10K+ reviews: 5% reduction
        1000: 1.00,           # 1K+ reviews: baseline
        0: 1.10               # <1K reviews: 10% premium (niche/growing)
    }

    @staticmethod
    def get_rating_multiplier(rating: float) -> float:
        """
        Get revenue multiplier based on app rating.

        Args:
            rating: App rating (0-5)

        Returns:
            Multiplier to apply to base revenue
        """
        if rating >= 5.0:
            return EarningsEstimator.RATING_MULTIPLIERS[5.0]
        elif rating >= 4.5:
            return EarningsEstimator.RATING_MULTIPLIERS[4.5]
        elif rating >= 4.0:
            return EarningsEstimator.RATING_MULTIPLIERS[4.0]
        elif rating >= 3.5:
            return EarningsEstimator.RATING_MULTIPLIERS[3.5]
        elif rating >= 3.0:
            return EarningsEstimator.RATING_MULTIPLIERS[3.0]
        elif rating >= 2.5:
            return EarningsEstimator.RATING_MULTIPLIERS[2.5]
        elif rating >= 2.0:
            return EarningsEstimator.RATING_MULTIPLIERS[2.0]
        else:
            return EarningsEstimator.RATING_MULTIPLIERS[0.0]

    @staticmethod
    def get_saturation_multiplier(review_count: int) -> float:
        """
        Get market saturation multiplier based on review count.

        Args:
            review_count: Number of reviews

        Returns:
            Multiplier to apply to revenue estimate
        """
        if review_count >= 1000000:
            return EarningsEstimator.MARKET_SATURATION_MULTIPLIERS[1000000]
        elif review_count >= 500000:
            return EarningsEstimator.MARKET_SATURATION_MULTIPLIERS[500000]
        elif review_count >= 100000:
            return EarningsEstimator.MARKET_SATURATION_MULTIPLIERS[100000]
        elif review_count >= 10000:
            return EarningsEstimator.MARKET_SATURATION_MULTIPLIERS[10000]
        elif review_count >= 1000:
            return EarningsEstimator.MARKET_SATURATION_MULTIPLIERS[1000]
        else:
            return EarningsEstimator.MARKET_SATURATION_MULTIPLIERS[0]

    @staticmethod
    def estimate_downloads_from_reviews(
        review_count: int,
        review_rate: float = 0.02
    ) -> int:
        """
        Estimate total downloads from review count.

        Industry average: 2% of users leave reviews
        Range: 1-5% depending on category and engagement

        Args:
            review_count: Number of reviews
            review_rate: Estimated review rate (default 2%)

        Returns:
            Estimated download count
        """
        if review_rate <= 0:
            review_rate = 0.02

        estimated_downloads = int(review_count / review_rate)
        return estimated_downloads

    @staticmethod
    def estimate_annual_earnings(
        review_count: int,
        rating: float,
        category: str = "Unknown",
        review_rate: float = 0.02,
        days_active: int = 365
    ) -> Dict[str, float]:
        """
        Estimate annual earnings for an app.

        Formula:
        1. Estimate downloads from reviews
        2. Get base revenue per download from category
        3. Apply rating multiplier
        4. Apply market saturation multiplier
        5. Calculate annual estimate

        Args:
            review_count: Number of reviews
            rating: App rating (0-5)
            category: App category
            review_rate: Estimated percentage of users who review (0.02 = 2%)
            days_active: Days since app release or custom period

        Returns:
            Dictionary with earnings estimates:
            {
                'estimated_downloads': int,
                'base_revenue_per_download': float,
                'rating_multiplier': float,
                'saturation_multiplier': float,
                'revenue_per_download': float,
                'daily_earnings': float,
                'monthly_earnings': float,
                'annual_earnings': float,
                'confidence': str
            }
        """
        review_count = int(review_count or 0)
        rating = float(rating or 0.0)
        category = str(category or "Unknown")

        # Estimate downloads
        estimated_downloads = EarningsEstimator.estimate_downloads_from_reviews(
            review_count, review_rate
        )

        # Get base revenue per download
        base_revenue = EarningsEstimator.REVENUE_PER_DOWNLOAD_BY_CATEGORY.get(
            category,
            EarningsEstimator.REVENUE_PER_DOWNLOAD_BY_CATEGORY["Unknown"]
        )

        # Get multipliers
        rating_mult = EarningsEstimator.get_rating_multiplier(rating)
        saturation_mult = EarningsEstimator.get_saturation_multiplier(review_count)

        # Calculate effective revenue per download
        revenue_per_download = base_revenue * rating_mult * saturation_mult

        # Calculate earnings
        total_revenue = estimated_downloads * revenue_per_download
        daily_earnings = total_revenue / days_active if days_active > 0 else 0
        monthly_earnings = daily_earnings * 30
        annual_earnings = daily_earnings * 365

        # Determine confidence level
        if review_count >= 10000:
            confidence = "High"
        elif review_count >= 1000:
            confidence = "Medium"
        else:
            confidence = "Low"

        return {
            "estimated_downloads": estimated_downloads,
            "base_revenue_per_download": base_revenue,
            "rating_multiplier": round(rating_mult, 2),
            "saturation_multiplier": round(saturation_mult, 2),
            "revenue_per_download": round(revenue_per_download, 2),
            "daily_earnings": round(daily_earnings, 2),
            "monthly_earnings": round(monthly_earnings, 2),
            "annual_earnings": round(annual_earnings, 2),
            "confidence": confidence
        }

    @staticmethod
    def estimate_batch_earnings(
        apps_df: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Estimate earnings for multiple apps.

        Args:
            apps_df: DataFrame with columns: category, rating, review_count

        Returns:
            DataFrame with added earnings columns
        """
        earnings_data = []

        for _, row in apps_df.iterrows():
            earnings = EarningsEstimator.estimate_annual_earnings(
                review_count=int(row.get("review_count", 0)),
                rating=float(row.get("rating", 0.0)),
                category=str(row.get("category", "Unknown"))
            )
            earnings_data.append(earnings)

        earnings_df = pd.DataFrame(earnings_data)
        return pd.concat([apps_df.reset_index(drop=True), earnings_df], axis=1)


class MetricsCalculator:
    """Advanced metrics and analysis calculations"""

    @staticmethod
    def calculate_growth_rate(
        current_value: float,
        previous_value: float,
        days: int = 1
    ) -> float:
        """
        Calculate growth rate between two values.

        Args:
            current_value: Current metric value
            previous_value: Previous metric value
            days: Number of days between measurements

        Returns:
            Growth rate as percentage
        """
        if previous_value == 0:
            return 0.0

        growth = ((current_value - previous_value) / previous_value) * 100
        return round(growth, 2)

    @staticmethod
    def calculate_trend_score(
        values: List[float],
        weights: Optional[List[float]] = None
    ) -> float:
        """
        Calculate trend score from historical values.

        Positive score = uptrend
        Negative score = downtrend

        Args:
            values: List of metric values (chronological order)
            weights: Optional weights for each value (recent more important)

        Returns:
            Trend score (-100 to +100)
        """
        if len(values) < 2:
            return 0.0

        if weights is None:
            # Exponential weights (recent values more important)
            weights = [2 ** i for i in range(len(values))]

        # Normalize weights
        total_weight = sum(weights)
        weights = [w / total_weight for w in weights]

        # Calculate weighted average
        weighted_avg = sum(v * w for v, w in zip(values, weights))

        # Calculate trend
        trend = 0.0
        for i in range(1, len(values)):
            change = values[i] - values[i - 1]
            trend += change * weights[i]

        # Normalize to -100 to +100 range
        max_change = max(abs(v) for v in values) if values else 1
        if max_change > 0:
            trend = (trend / max_change) * 100

        return round(trend, 2)

    @staticmethod
    def calculate_popularity_index(
        rating: float,
        review_count: int,
        rank: Optional[int] = None
    ) -> float:
        """
        Calculate popularity index (0-100).

        Combines rating, review count, and ranking.

        Args:
            rating: App rating (0-5)
            review_count: Number of reviews
            rank: App rank in category (optional, lower is better)

        Returns:
            Popularity score 0-100
        """
        rating = float(rating or 0.0)
        review_count = int(review_count or 0)

        # Rating component (0-25 points)
        rating_score = (rating / 5.0) * 25

        # Review count component (0-50 points)
        # Log scale: 1K = 10, 10K = 20, 100K = 30, 1M = 50
        review_score = min(50, 10 + (10 * (1 + np.log10(max(1, int(review_count or 0))) / 6)))

        # Rank component (0-25 points, if available)
        rank_score = 0
        if rank is not None and rank > 0:
            rank_score = max(0, 25 - (rank / 100))

        total_score = rating_score + review_score + rank_score
        return round(min(100, total_score), 2)


class DataFormatter:
    """Utilities for formatting data for display"""

    @staticmethod
    def format_currency(amount: float, symbol: str = "$") -> str:
        """Format number as currency"""
        if amount >= 1_000_000:
            return f"{symbol}{amount / 1_000_000:.2f}M"
        elif amount >= 1_000:
            return f"{symbol}{amount / 1_000:.2f}K"
        else:
            return f"{symbol}{amount:.2f}"

    @staticmethod
    def format_large_number(num: int) -> str:
        """Format large number with K, M, B suffixes"""
        if num >= 1_000_000_000:
            return f"{num / 1_000_000_000:.2f}B"
        elif num >= 1_000_000:
            return f"{num / 1_000_000:.2f}M"
        elif num >= 1_000:
            return f"{num / 1_000:.2f}K"
        else:
            return str(num)

    @staticmethod
    def format_percentage(value: float, decimals: int = 1) -> str:
        """Format number as percentage"""
        return f"{value:.{decimals}f}%"

    @staticmethod
    def format_rating(rating: float) -> str:
        """Format rating with stars"""
        stars = "★" * int(rating) + "☆" * (5 - int(rating))
        return f"{stars} {rating:.1f}"


if __name__ == "__main__":
    # Test earnings estimation
    logging.basicConfig(level=logging.INFO)

    test_cases = [
        {"review_count": 500000, "rating": 4.5, "category": "Games"},
        {"review_count": 50000, "rating": 4.0, "category": "Productivity"},
        {"review_count": 5000, "rating": 3.5, "category": "Social"},
        {"review_count": 500, "rating": 3.0, "category": "Utilities"},
    ]

    print("=" * 80)
    print("EARNINGS ESTIMATION TEST")
    print("=" * 80)

    for app in test_cases:
        earnings = EarningsEstimator.estimate_annual_earnings(
            review_count=app["review_count"],
            rating=app["rating"],
            category=app["category"]
        )
        print(f"\nApp: {app['category']}")
        print(f"  Reviews: {app['review_count']:,} | Rating: {app['rating']}")
        print(f"  Est. Downloads: {DataFormatter.format_large_number(earnings['estimated_downloads'])}")
        print(f"  Daily: {DataFormatter.format_currency(earnings['daily_earnings'])}")
        print(f"  Monthly: {DataFormatter.format_currency(earnings['monthly_earnings'])}")
        print(f"  Annual: {DataFormatter.format_currency(earnings['annual_earnings'])}")
        print(f"  Confidence: {earnings['confidence']}")

    print("\n" + "=" * 80)
