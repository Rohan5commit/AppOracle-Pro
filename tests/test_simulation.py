"""Tests for Monte Carlo simulation."""

import pytest
from datetime import date, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import Base, App, AppMetric
from metrics.simulation import monte_carlo_category_growth


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    app = App(
        name="Test App",
        category="Games",
        app_store_url="https://example.com/1",
        rating=4.5,
        review_count=10000,
    )
    s.add(app)
    s.flush()
    for i in range(10):
        s.add(
            AppMetric(
                app_id=app.id,
                date=date.today() - timedelta(days=30 - i * 3),
                review_count=8000 + i * 200,
                rating=4.5,
            )
        )
    s.commit()
    yield s
    s.close()


def test_monte_carlo_percentile_ordering(session):
    result = monte_carlo_category_growth(session, "Games", simulations=200)
    if result["status"] == "ok":
        assert result["percentile_5"] <= result["median_growth_pct"] <= result["percentile_95"]
