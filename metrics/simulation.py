"""
Statistical Monte Carlo forecasting from AppMetric time series.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

import numpy as np
from sqlalchemy.orm import Session

from metrics.estimates import MODEL_VERSION

logger = logging.getLogger(__name__)

DEFAULT_SIMULATIONS = 1000


def _category_review_series(session: Session, category: str, days: int = 90) -> List[float]:
    from models import App, AppMetric

    cutoff = date.today() - timedelta(days=days)
    apps = session.query(App.id).filter(App.category == category).all()
    if not apps:
        return []
    app_ids = [a.id for a in apps]
    metrics = (
        session.query(AppMetric)
        .filter(AppMetric.app_id.in_(app_ids), AppMetric.date >= cutoff)
        .order_by(AppMetric.date.asc())
        .all()
    )
    if not metrics:
        return []

    by_date: Dict[date, List[int]] = {}
    for m in metrics:
        by_date.setdefault(m.date, []).append(int(m.review_count or 0))

    daily_totals = [sum(v) for _, v in sorted(by_date.items())]
    return [float(x) for x in daily_totals if x > 0]


def monte_carlo_category_growth(
    session: Session,
    category: str,
    simulations: int = DEFAULT_SIMULATIONS,
    forecast_days: int = 30,
) -> Dict[str, Any]:
    """
    Run Monte Carlo on category review-volume trend.

    Returns percentiles and growth statistics for UI and PredictionRun storage.
    """
    series = _category_review_series(session, category)
    if len(series) < 3:
        return {
            "category": category,
            "status": "insufficient_data",
            "simulations": 0,
            "median_growth_pct": 0.0,
            "percentile_5": 0.0,
            "percentile_95": 0.0,
            "mean_growth_pct": 0.0,
            "volatility": 0.0,
            "probability_positive_growth": 0.0,
            "model_version": MODEL_VERSION,
        }

    values = np.array(series, dtype=float)
    log_returns = np.diff(np.log(values + 1.0))
    mu = float(np.mean(log_returns))
    sigma = float(np.std(log_returns)) if len(log_returns) > 1 else 0.05
    last = float(values[-1])

    rng = np.random.default_rng(42)
    terminal_growths = []
    for _ in range(simulations):
        shocks = rng.normal(mu, sigma, forecast_days)
        path = last * np.exp(np.cumsum(shocks))
        terminal_growths.append((path[-1] - last) / max(last, 1.0) * 100.0)

    arr = np.array(terminal_growths)
    p5, p50, p95 = np.percentile(arr, [5, 50, 95])

    return {
        "category": category,
        "status": "ok",
        "simulations": simulations,
        "median_growth_pct": round(float(p50), 2),
        "percentile_5": round(float(p5), 2),
        "percentile_95": round(float(p95), 2),
        "mean_growth_pct": round(float(np.mean(arr)), 2),
        "volatility": round(float(np.std(arr)), 2),
        "probability_positive_growth": round(float(np.mean(arr > 0) * 100), 2),
        "forecast_days": forecast_days,
        "model_version": MODEL_VERSION,
        "computed_at": datetime.utcnow().isoformat(),
    }


def simulate_all_categories(
    session: Session,
    simulations: int = DEFAULT_SIMULATIONS,
) -> List[Dict[str, Any]]:
    from models import App

    categories = [c[0] for c in session.query(App.category).distinct().all() if c[0]]
    results = []
    for cat in categories:
        results.append(monte_carlo_category_growth(session, cat, simulations=simulations))
    return results


def persist_prediction_run(
    session: Session,
    result: Dict[str, Any],
    run_type: str = "category_growth",
    source: str = "simulation",
) -> None:
    from models import PredictionRun, PredictionSourceEnum

    src_enum = PredictionSourceEnum.SIMULATION
    if source == "grok":
        src_enum = PredictionSourceEnum.GROK
    elif source == "mock":
        src_enum = PredictionSourceEnum.MOCK

    run = PredictionRun(
        category=result.get("category"),
        run_type=run_type,
        source=src_enum,
        params_json={"simulations": result.get("simulations"), "forecast_days": result.get("forecast_days")},
        results_json=result,
        model_version=result.get("model_version", MODEL_VERSION),
    )
    session.add(run)
    session.commit()
