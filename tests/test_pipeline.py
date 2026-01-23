"""
Test Suite for Data Pipeline

Tests for:
- RSS feed fetching and parsing
- Data normalization
- Database upsert operations
- Earnings estimation
- Metrics calculation

References: data/pipeline.py, utils.py, models.py
"""

import pytest
from datetime import datetime, date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import pandas as pd
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.pipeline import (
    DataFetcher,
    DataParser,
    DatabaseUpserter,
    DatabaseConfig,
    MetricsCalculator as PipelineMetricsCalculator
)
from utils import EarningsEstimator, MetricsCalculator, DataFormatter
from models import Base, RSSFeed, App, AppMetric, DailyMetric, FeedTypeEnum, FeedStatusEnum


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for testing"""
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


# ===========================
# Data Parser Tests
# ===========================

class TestDataParser:
    """Tests for DataParser module"""

    @staticmethod
    def get_sample_feed_data():
        """Get sample RSS feed data for testing"""
        return {
            "entries": [
                {
                    "title": "Instagram",
                    "link": "https://apps.apple.com/us/app/instagram/id389801252",
                    "published": "2024-01-20T10:00:00Z",
                    "published_parsed": (2024, 1, 20, 10, 0, 0, 5, 21, 0),
                    "summary": "Photo and video sharing social network",
                    "author": "Meta Platforms",
                    "category": "Social",
                    "rating": 4.5,
                    "review_count": 1500000
                },
                {
                    "title": "Candy Crush",
                    "link": "https://apps.apple.com/us/app/candy-crush/id553834731",
                    "published": "2024-01-19T10:00:00Z",
                    "published_parsed": (2024, 1, 19, 10, 0, 0, 4, 20, 0),
                    "summary": "Match 3 puzzle game",
                    "author": "King",
                    "category": "Games",
                    "rating": 4.2,
                    "review_count": 800000
                },
            ],
            "feed": {"title": "Top Apps"},
            "status": 200,
            "error": None
        }

    def test_parse_to_df_apple(self):
        """Test parsing Apple RSS feed data"""
        feed_data = self.get_sample_feed_data()
        df = DataParser.parse_to_df(feed_data, "apple")

        assert len(df) == 2
        assert "title" in df.columns
        assert "link" in df.columns
        assert df.iloc[0]["title"] == "Instagram"
        assert df.iloc[0]["rating"] == 4.5
        assert df.iloc[1]["review_count"] == 800000

    def test_parse_to_df_empty(self):
        """Test parsing empty feed"""
        feed_data = {"entries": [], "feed": {}, "status": 200, "error": None}
        df = DataParser.parse_to_df(feed_data)

        assert df.empty

    def test_normalize_app_data(self):
        """Test data normalization"""
        feed_data = self.get_sample_feed_data()
        df = DataParser.parse_to_df(feed_data, "apple")
        normalized_df = DataParser.normalize_app_data(df)

        assert len(normalized_df) == 2
        assert normalized_df["rating"].isna().sum() == 0
        assert normalized_df["review_count"].isna().sum() == 0


# ===========================
# Database Upserter Tests
# ===========================

class TestDatabaseUpserter:
    """Tests for DatabaseUpserter module"""

    def test_upsert_new_apps(self, db_session):
        """Test upserting new apps"""
        # Create sample data
        feed_data = TestDataParser.get_sample_feed_data()
        df = DataParser.parse_to_df(feed_data, "apple")
        df = DataParser.normalize_app_data(df)

        # Upsert to database
        inserted, updated, errors = DatabaseUpserter.upsert_db(df, "apple", db_session)

        assert inserted == 2
        assert updated == 0
        assert errors == 0

        # Verify apps were created
        apps = db_session.query(App).all()
        assert len(apps) == 2
        assert apps[0].name == "Instagram"
        assert apps[1].name == "Candy Crush"

    def test_upsert_update_existing(self, db_session):
        """Test updating existing apps"""
        # Create initial apps
        feed_data = TestDataParser.get_sample_feed_data()
        df = DataParser.parse_to_df(feed_data, "apple")
        df = DataParser.normalize_app_data(df)

        inserted, _, _ = DatabaseUpserter.upsert_db(df, "apple", db_session)
        assert inserted == 2

        # Update with new data
        updated_feed = TestDataParser.get_sample_feed_data()
        updated_feed["entries"][0]["rating"] = 4.8
        updated_feed["entries"][0]["review_count"] = 2000000

        df2 = DataParser.parse_to_df(updated_feed, "apple")
        df2 = DataParser.normalize_app_data(df2)

        inserted2, updated, errors = DatabaseUpserter.upsert_db(df2, "apple", db_session)

        assert inserted2 == 0
        assert updated == 2
        assert errors == 0

        # Verify app was updated
        instagram = db_session.query(App).filter_by(name="Instagram").first()
        assert instagram.rating == 4.8
        assert instagram.review_count == 2000000

    def test_upsert_empty_dataframe(self, db_session):
        """Test upserting empty DataFrame"""
        df = pd.DataFrame()
        inserted, updated, errors = DatabaseUpserter.upsert_db(df, "apple", db_session)

        assert inserted == 0
        assert updated == 0
        assert errors == 0


# ===========================
# Earnings Estimator Tests
# ===========================

class TestEarningsEstimator:
    """Tests for earnings estimation"""

    def test_estimate_annual_earnings_games(self):
        """Test earnings estimation for games"""
        earnings = EarningsEstimator.estimate_annual_earnings(
            review_count=500000,
            rating=4.5,
            category="Games"
        )

        assert "estimated_downloads" in earnings
        assert "annual_earnings" in earnings
        assert earnings["estimated_downloads"] > 0
        assert earnings["annual_earnings"] > 0
        assert earnings["confidence"] == "High"

    def test_estimate_annual_earnings_productivity(self):
        """Test earnings estimation for productivity apps"""
        earnings = EarningsEstimator.estimate_annual_earnings(
            review_count=50000,
            rating=4.0,
            category="Productivity"
        )

        # Productivity apps have higher revenue per download
        assert earnings["base_revenue_per_download"] == 1.20

        # Medium confidence (50K reviews)
        assert earnings["confidence"] == "Medium"

    def test_estimate_annual_earnings_low_reviews(self):
        """Test earnings estimation with low reviews (low confidence)"""
        earnings = EarningsEstimator.estimate_annual_earnings(
            review_count=500,
            rating=3.0,
            category="Utilities"
        )

        assert earnings["confidence"] == "Low"
        assert "estimated_downloads" in earnings

    def test_rating_multiplier(self):
        """Test rating-based revenue multipliers"""
        assert EarningsEstimator.get_rating_multiplier(5.0) == 1.30
        assert EarningsEstimator.get_rating_multiplier(4.0) == 1.10
        assert EarningsEstimator.get_rating_multiplier(2.0) == 0.70

    def test_saturation_multiplier(self):
        """Test market saturation multipliers"""
        assert EarningsEstimator.get_saturation_multiplier(1000000) == 0.80
        assert EarningsEstimator.get_saturation_multiplier(10000) == 0.95
        assert EarningsEstimator.get_saturation_multiplier(500) == 1.10

    def test_estimate_downloads_from_reviews(self):
        """Test download estimation from reviews"""
        # Default 2% review rate
        downloads = EarningsEstimator.estimate_downloads_from_reviews(
            review_count=100000,
            review_rate=0.02
        )

        assert downloads == 5000000  # 100K / 0.02

    def test_estimate_batch_earnings(self):
        """Test batch earnings estimation"""
        df = pd.DataFrame([
            {"review_count": 500000, "rating": 4.5, "category": "Games"},
            {"review_count": 50000, "rating": 4.0, "category": "Productivity"},
            {"review_count": 5000, "rating": 3.5, "category": "Social"},
        ])

        result_df = EarningsEstimator.estimate_batch_earnings(df)

        assert len(result_df) == 3
        assert "annual_earnings" in result_df.columns
        assert result_df.iloc[0]["annual_earnings"] > 0


# ===========================
# Metrics Calculator Tests
# ===========================

class TestMetricsCalculator:
    """Tests for metrics calculations"""

    def test_calculate_growth_rate(self):
        """Test growth rate calculation"""
        growth = MetricsCalculator.calculate_growth_rate(
            current_value=110,
            previous_value=100
        )

        assert growth == 10.0

    def test_calculate_growth_rate_zero_previous(self):
        """Test growth rate with zero previous value"""
        growth = MetricsCalculator.calculate_growth_rate(
            current_value=100,
            previous_value=0
        )

        assert growth == 0.0

    def test_calculate_popularity_index(self):
        """Test popularity index calculation"""
        score = MetricsCalculator.calculate_popularity_index(
            rating=4.5,
            review_count=100000,
            rank=10
        )

        assert 0 <= score <= 100

    def test_calculate_trend_score(self):
        """Test trend score calculation"""
        values = [100, 105, 110, 115, 120]
        trend = MetricsCalculator.calculate_trend_score(values)

        assert trend > 0  # Uptrend

    def test_calculate_trend_score_downtrend(self):
        """Test downtrend detection"""
        values = [100, 95, 90, 85, 80]
        trend = MetricsCalculator.calculate_trend_score(values)

        assert trend < 0  # Downtrend


# ===========================
# Data Formatter Tests
# ===========================

class TestDataFormatter:
    """Tests for data formatting utilities"""

    def test_format_currency(self):
        """Test currency formatting"""
        assert DataFormatter.format_currency(1000000) == "$1.00M"
        assert DataFormatter.format_currency(1000) == "$1.00K"
        assert DataFormatter.format_currency(100.50) == "$100.50"

    def test_format_large_number(self):
        """Test large number formatting"""
        assert DataFormatter.format_large_number(1000000000) == "1.00B"
        assert DataFormatter.format_large_number(1000000) == "1.00M"
        assert DataFormatter.format_large_number(1000) == "1.00K"

    def test_format_percentage(self):
        """Test percentage formatting"""
        assert DataFormatter.format_percentage(10.5) == "10.5%"
        assert DataFormatter.format_percentage(33.333, decimals=2) == "33.33%"


# ===========================
# Integration Tests
# ===========================

class TestIntegration:
    """Integration tests combining multiple components"""

    def test_full_pipeline_flow(self, db_session):
        """Test complete pipeline flow"""
        # 1. Parse sample data
        feed_data = TestDataParser.get_sample_feed_data()
        df = DataParser.parse_to_df(feed_data, "apple")
        df = DataParser.normalize_app_data(df)

        # 2. Upsert to database
        inserted, updated, errors = DatabaseUpserter.upsert_db(df, "apple", db_session)
        assert inserted == 2

        # 3. Verify apps exist
        apps = db_session.query(App).all()
        assert len(apps) == 2

        # 4. Calculate metrics for each app
        for app in apps:
            earnings = EarningsEstimator.estimate_annual_earnings(
                review_count=app.review_count,
                rating=app.rating,
                category=app.category
            )
            assert earnings["annual_earnings"] > 0

            pop_index = MetricsCalculator.calculate_popularity_index(
                rating=app.rating,
                review_count=app.review_count
            )
            assert 0 <= pop_index <= 100

    def test_app_with_metrics(self, db_session):
        """Test app with associated metrics"""
        # Create app
        app = App(
            name="Test App",
            app_store_url="https://example.com/test",
            category="Productivity",
            rating=4.5,
            review_count=100000
        )
        db_session.add(app)
        db_session.flush()

        # Create metrics
        metric = AppMetric(
            app_id=app.id,
            date=date.today(),
            rating=4.5,
            review_count=100000,
            rank=1,
            featured=True
        )
        db_session.add(metric)
        db_session.commit()

        # Query and verify
        retrieved_app = db_session.query(App).filter_by(name="Test App").first()
        assert len(retrieved_app.metrics) == 1
        assert retrieved_app.metrics[0].rank == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
