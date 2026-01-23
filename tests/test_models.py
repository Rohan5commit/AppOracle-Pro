"""
Test suite for SQLAlchemy models.

Tests model creation, relationships, and database operations.
"""

import pytest
from datetime import datetime, date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import Base, RSSFeed, App, AppMetric, DailyMetric, DataSnapshot, FeedTypeEnum, FeedStatusEnum


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for testing"""
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


class TestRSSFeed:
    """Test cases for RSSFeed model"""

    def test_rss_feed_creation(self, db_session):
        """Test creating an RSS feed"""
        feed = RSSFeed(
            name="Apple App Store",
            url="https://rss.apple.com/feeds/apps/",
            feed_type=FeedTypeEnum.APPLE
        )
        db_session.add(feed)
        db_session.commit()

        result = db_session.query(RSSFeed).filter_by(name="Apple App Store").first()
        assert result is not None
        assert result.url == "https://rss.apple.com/feeds/apps/"
        assert result.status == FeedStatusEnum.ACTIVE

    def test_rss_feed_unique_constraint(self, db_session):
        """Test that feed names must be unique"""
        feed1 = RSSFeed(
            name="Test Feed",
            url="https://example.com/feed1",
            feed_type=FeedTypeEnum.APPLE
        )
        feed2 = RSSFeed(
            name="Test Feed",
            url="https://example.com/feed2",
            feed_type=FeedTypeEnum.GOOGLE_CHALLENGES
        )

        db_session.add(feed1)
        db_session.commit()

        db_session.add(feed2)
        with pytest.raises(Exception):  # IntegrityError
            db_session.commit()


class TestApp:
    """Test cases for App model"""

    def test_app_creation(self, db_session):
        """Test creating an app"""
        app = App(
            name="Instagram",
            category="Social",
            developer="Meta Platforms",
            app_store_url="https://apps.apple.com/us/app/instagram/id389801252",
            rating=4.5,
            review_count=1000000
        )
        db_session.add(app)
        db_session.commit()

        result = db_session.query(App).filter_by(name="Instagram").first()
        assert result is not None
        assert result.category == "Social"
        assert result.rating == 4.5

    def test_app_with_rss_feed(self, db_session):
        """Test app relationship with RSS feed"""
        feed = RSSFeed(
            name="Test Feed",
            url="https://example.com/feed",
            feed_type=FeedTypeEnum.APPLE
        )
        db_session.add(feed)
        db_session.flush()

        app = App(
            name="Test App",
            app_store_url="https://example.com/app",
            rss_feed_id=feed.id
        )
        db_session.add(app)
        db_session.commit()

        result = db_session.query(App).filter_by(name="Test App").first()
        assert result.rss_feed is not None
        assert result.rss_feed.name == "Test Feed"


class TestAppMetric:
    """Test cases for AppMetric model"""

    def test_app_metric_creation(self, db_session):
        """Test creating app metrics"""
        app = App(
            name="Test App",
            app_store_url="https://example.com/app"
        )
        db_session.add(app)
        db_session.flush()

        metric = AppMetric(
            app_id=app.id,
            date=date.today(),
            rank=1,
            rating=4.8,
            review_count=50000
        )
        db_session.add(metric)
        db_session.commit()

        result = db_session.query(AppMetric).filter_by(app_id=app.id).first()
        assert result is not None
        assert result.rank == 1
        assert result.rating == 4.8


class TestDailyMetric:
    """Test cases for DailyMetric model"""

    def test_daily_metric_creation(self, db_session):
        """Test creating daily metrics"""
        metric = DailyMetric(
            date=date.today(),
            total_apps_tracked=2847,
            new_apps_discovered=154,
            avg_rating=4.2
        )
        db_session.add(metric)
        db_session.commit()

        result = db_session.query(DailyMetric).filter_by(date=date.today()).first()
        assert result is not None
        assert result.total_apps_tracked == 2847
        assert result.avg_rating == 4.2


class TestDataSnapshot:
    """Test cases for DataSnapshot model"""

    def test_data_snapshot_creation(self, db_session):
        """Test creating a data snapshot"""
        snapshot = DataSnapshot(
            snapshot_date=date.today(),
            apps_count=2847,
            data_json={"status": "complete"}
        )
        db_session.add(snapshot)
        db_session.commit()

        result = db_session.query(DataSnapshot).filter_by(snapshot_date=date.today()).first()
        assert result is not None
        assert result.apps_count == 2847


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
