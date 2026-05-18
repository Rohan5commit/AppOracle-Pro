"""
Unified earnings and download estimation (single source of truth).

Used by utils.py, data/pipeline.py, data/seed.py, and all Streamlit pages.
"""

from __future__ import annotations

from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd

MODEL_VERSION = "v1.0"
DEFAULT_REVIEW_RATE = 0.02


# Revenue per download (USD) by App Store category
REVENUE_PER_DOWNLOAD_BY_CATEGORY: Dict[str, float] = {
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
    "Photo & Video": 0.55,
    "Developer Tools": 1.80,
    "Food & Drink": 0.65,
    "Books": 0.70,
    "Magazines & Newspapers": 0.25,
    "Kids": 0.45,
    "Catalogs": 0.30,
    "Unknown": 0.50,
}

RATING_MULTIPLIERS = {
    5.0: 1.30,
    4.5: 1.20,
    4.0: 1.10,
    3.5: 1.00,
    3.0: 0.90,
    2.5: 0.80,
    2.0: 0.70,
    0.0: 0.50,
}

MARKET_SATURATION_MULTIPLIERS = {
    1_000_000: 0.80,
    500_000: 0.85,
    100_000: 0.90,
    10_000: 0.95,
    1_000: 1.00,
    0: 1.10,
}


def _normalize_category(category: Optional[str]) -> str:
    if not category:
        return "Unknown"
    cat = str(category).strip()
    return cat if cat in REVENUE_PER_DOWNLOAD_BY_CATEGORY else "Unknown"


def reviews_to_downloads(review_count: int, review_rate: float = DEFAULT_REVIEW_RATE) -> int:
    """Estimate total downloads from review count (industry default 2% review rate)."""
    review_count = int(review_count or 0)
    if review_rate <= 0:
        review_rate = DEFAULT_REVIEW_RATE
    return int(review_count / review_rate)


def estimate_downloads_from_reviews(review_count: int, review_rate: float = DEFAULT_REVIEW_RATE) -> int:
    """Alias for backward compatibility."""
    return reviews_to_downloads(review_count, review_rate)


def get_rating_multiplier(rating: float) -> float:
    rating = float(rating or 0.0)
    if rating >= 5.0:
        return RATING_MULTIPLIERS[5.0]
    if rating >= 4.5:
        return RATING_MULTIPLIERS[4.5]
    if rating >= 4.0:
        return RATING_MULTIPLIERS[4.0]
    if rating >= 3.5:
        return RATING_MULTIPLIERS[3.5]
    if rating >= 3.0:
        return RATING_MULTIPLIERS[3.0]
    if rating >= 2.5:
        return RATING_MULTIPLIERS[2.5]
    if rating >= 2.0:
        return RATING_MULTIPLIERS[2.0]
    return RATING_MULTIPLIERS[0.0]


def get_saturation_multiplier(review_count: int) -> float:
    review_count = int(review_count or 0)
    if review_count >= 1_000_000:
        return MARKET_SATURATION_MULTIPLIERS[1_000_000]
    if review_count >= 500_000:
        return MARKET_SATURATION_MULTIPLIERS[500_000]
    if review_count >= 100_000:
        return MARKET_SATURATION_MULTIPLIERS[100_000]
    if review_count >= 10_000:
        return MARKET_SATURATION_MULTIPLIERS[10_000]
    if review_count >= 1_000:
        return MARKET_SATURATION_MULTIPLIERS[1_000]
    return MARKET_SATURATION_MULTIPLIERS[0]


def revenue_per_download(
    category: str,
    rating: float,
    review_count: int,
) -> Tuple[float, float, float]:
    """
    Effective revenue per download after rating and saturation adjustments.

    Returns:
        (base_revenue, rating_multiplier, saturation_multiplier)
    """
    category = _normalize_category(category)
    base = REVENUE_PER_DOWNLOAD_BY_CATEGORY.get(category, REVENUE_PER_DOWNLOAD_BY_CATEGORY["Unknown"])
    rating_mult = get_rating_multiplier(rating)
    saturation_mult = get_saturation_multiplier(review_count)
    return base, rating_mult, saturation_mult


def earnings_confidence(review_count: int) -> str:
    review_count = int(review_count or 0)
    if review_count >= 10_000:
        return "High"
    if review_count >= 1_000:
        return "Medium"
    return "Low"


def earnings_percentile_bands(annual_earnings: float, review_count: int) -> Dict[str, float]:
    """
    Derive P10/P50/P90 bands from point estimate and review volume.

    Wider bands when review data is sparse.
    """
    annual = float(annual_earnings or 0)
    review_count = int(review_count or 0)
    if review_count >= 10_000:
        spread = 0.15
    elif review_count >= 1_000:
        spread = 0.25
    else:
        spread = 0.40
    return {
        "p10": round(annual * (1 - spread), 2),
        "p50": round(annual, 2),
        "p90": round(annual * (1 + spread), 2),
    }


class EarningsEstimator:
    """Facade matching legacy utils.EarningsEstimator API."""

    REVENUE_PER_DOWNLOAD_BY_CATEGORY = REVENUE_PER_DOWNLOAD_BY_CATEGORY
    RATING_MULTIPLIERS = RATING_MULTIPLIERS
    MARKET_SATURATION_MULTIPLIERS = MARKET_SATURATION_MULTIPLIERS

    get_rating_multiplier = staticmethod(get_rating_multiplier)
    get_saturation_multiplier = staticmethod(get_saturation_multiplier)
    estimate_downloads_from_reviews = staticmethod(estimate_downloads_from_reviews)

    @staticmethod
    def estimate_annual_earnings(
        review_count: int,
        rating: float,
        category: str = "Unknown",
        review_rate: float = DEFAULT_REVIEW_RATE,
        days_active: int = 365,
        rank: Optional[int] = None,
    ) -> Dict[str, float]:
        review_count = int(review_count or 0)
        rating = float(rating or 0.0)
        category = _normalize_category(category)

        estimated_downloads = reviews_to_downloads(review_count, review_rate)
        base_revenue, rating_mult, saturation_mult = revenue_per_download(
            category, rating, review_count
        )

        # Rank boost: top charts earn more per download (up to +15%)
        rank_mult = 1.0
        if rank is not None and rank > 0:
            rank_mult = 1.0 + max(0, (100 - min(rank, 100)) / 1000)

        revenue_per_dl = base_revenue * rating_mult * saturation_mult * rank_mult
        total_revenue = estimated_downloads * revenue_per_dl
        daily_earnings = total_revenue / days_active if days_active > 0 else 0.0
        annual_earnings = daily_earnings * 365

        bands = earnings_percentile_bands(annual_earnings, review_count)

        return {
            "estimated_downloads": estimated_downloads,
            "base_revenue_per_download": base_revenue,
            "rating_multiplier": round(rating_mult, 2),
            "saturation_multiplier": round(saturation_mult, 2),
            "rank_multiplier": round(rank_mult, 2),
            "revenue_per_download": round(revenue_per_dl, 2),
            "daily_earnings": round(daily_earnings, 2),
            "monthly_earnings": round(daily_earnings * 30, 2),
            "annual_earnings": round(annual_earnings, 2),
            "earnings_p10": bands["p10"],
            "earnings_p50": bands["p50"],
            "earnings_p90": bands["p90"],
            "confidence": earnings_confidence(review_count),
            "model_version": MODEL_VERSION,
        }

    @staticmethod
    def estimate_batch_earnings(apps_df: pd.DataFrame) -> pd.DataFrame:
        if apps_df is None or apps_df.empty:
            return apps_df
        earnings_data = []
        for _, row in apps_df.iterrows():
            earnings_data.append(
                EarningsEstimator.estimate_annual_earnings(
                    review_count=int(row.get("review_count", 0)),
                    rating=float(row.get("rating", 0.0)),
                    category=str(row.get("category", "Unknown")),
                    rank=row.get("current_rank") if pd.notna(row.get("current_rank")) else None,
                )
            )
        return pd.concat([apps_df.reset_index(drop=True), pd.DataFrame(earnings_data)], axis=1)


def total_downloads_estimate_for_apps(apps) -> int:
    """Sum estimated downloads across App ORM objects or dict rows."""
    total = 0
    for app in apps:
        reviews = getattr(app, "review_count", None) or app.get("review_count", 0)
        total += reviews_to_downloads(int(reviews or 0))
    return total
