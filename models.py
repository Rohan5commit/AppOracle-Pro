"""
SQLAlchemy ORM Models for AppOracle Pro

Defines the database schema for:
- Applications tracking
- Daily metrics aggregation
- App metrics time-series data
- RSS feed management
- Data snapshots for backup
"""

from datetime import datetime
from enum import Enum
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Date, Boolean, JSON, ForeignKey, Enum as SQLEnum, UniqueConstraint, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class FeedTypeEnum(str, Enum):
    """Enumeration for RSS feed types"""
    APPLE = "apple"
    GOOGLE_CHALLENGES = "google_challenges"


class FeedStatusEnum(str, Enum):
    """Enumeration for RSS feed status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"


class PredictionSourceEnum(str, Enum):
    """Source of a prediction run"""
    SIMULATION = "simulation"
    GROK = "grok"
    MOCK = "mock"


class RSSFeed(Base):
    """
    Manages RSS feed sources for data collection.

    Attributes:
        id: Primary key
        name: Feed name (unique)
        url: Feed URL (unique)
        feed_type: Type of feed (apple, google_challenges)
        last_fetched: Timestamp of last fetch
        status: Current feed status (active, inactive, error)
        error_message: Last error message if status is error
    """
    __tablename__ = "rss_feeds"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    url = Column(String(512), unique=True, nullable=False)
    feed_type = Column(SQLEnum(FeedTypeEnum), nullable=False)
    last_fetched = Column(DateTime, nullable=True)
    status = Column(SQLEnum(FeedStatusEnum), default=FeedStatusEnum.ACTIVE, nullable=False)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    apps = relationship("App", back_populates="rss_feed")

    def __repr__(self):
        return f"<RSSFeed(name={self.name}, type={self.feed_type}, status={self.status})>"


class App(Base):
    """
    Central registry of tracked applications.

    Attributes:
        id: Primary key
        name: Application name (unique)
        category: App category
        description: App description
        developer: Developer name
        app_store_url: Link to app store (unique)
        icon_url: URL to app icon
        rating: Current rating (0-5)
        review_count: Total number of reviews
        current_rank: Current ranking in category
        rss_feed_id: Foreign key to source RSS feed
        first_seen: When app was first discovered
        last_updated: Last update timestamp
    """
    __tablename__ = "apps"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    category = Column(String(100), nullable=True, index=True)
    description = Column(Text, nullable=True)
    developer = Column(String(255), nullable=True)
    app_store_url = Column(String(512), unique=True, nullable=False)
    icon_url = Column(String(512), nullable=True)
    rating = Column(Float, default=0.0)
    review_count = Column(Integer, default=0)
    current_rank = Column(Integer, nullable=True)
    store_id = Column(String(64), nullable=True, index=True)
    bundle_id = Column(String(255), nullable=True, index=True)
    platform = Column(String(32), default="apple", nullable=False)
    last_ingest_source = Column(String(64), nullable=True)
    rss_feed_id = Column(Integer, ForeignKey("rss_feeds.id"), nullable=True)
    first_seen = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    rss_feed = relationship("RSSFeed", back_populates="apps")
    metrics = relationship("AppMetric", back_populates="app", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_app_category_rank", "category", "current_rank"),
    )

    def __repr__(self):
        return f"<App(name={self.name}, category={self.category}, rank={self.current_rank})>"


class AppMetric(Base):
    """
    Time-series metrics for individual applications.

    Attributes:
        id: Primary key
        app_id: Foreign key to App
        date: Metric date
        rank: App ranking on this date
        rating: App rating on this date
        review_count: Review count on this date
        downloads_estimate: Estimated downloads
        featured: Whether app was featured
        created_at: Record creation timestamp
    """
    __tablename__ = "app_metrics"

    id = Column(Integer, primary_key=True)
    app_id = Column(Integer, ForeignKey("apps.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    rank = Column(Integer, nullable=True)
    rating = Column(Float, nullable=True)
    review_count = Column(Integer, default=0)
    downloads_estimate = Column(Integer, nullable=True)
    featured = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    app = relationship("App", back_populates="metrics")

    __table_args__ = (
        UniqueConstraint("app_id", "date", name="unique_app_date"),
        Index("idx_app_metric_date_rank", "date", "rank"),
        Index("idx_app_metric_app_date", "app_id", "date"),
    )

    def __repr__(self):
        return f"<AppMetric(app_id={self.app_id}, date={self.date}, rank={self.rank})>"


class DailyMetric(Base):
    """
    Aggregated daily metrics across all apps.

    Attributes:
        id: Primary key
        date: Metric date (unique)
        total_apps_tracked: Total number of apps in database
        new_apps_discovered: Number of new apps discovered this day
        updated_apps: Number of apps updated this day
        avg_rating: Average rating across all apps
        total_downloads_estimate: Estimated total downloads
        created_at: Record creation timestamp
        updated_at: Last update timestamp
    """
    __tablename__ = "daily_metrics"

    id = Column(Integer, primary_key=True)
    date = Column(Date, unique=True, nullable=False, index=True)
    total_apps_tracked = Column(Integer, default=0)
    new_apps_discovered = Column(Integer, default=0)
    updated_apps = Column(Integer, default=0)
    avg_rating = Column(Float, default=0.0)
    total_downloads_estimate = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<DailyMetric(date={self.date}, apps={self.total_apps_tracked}, avg_rating={self.avg_rating})>"


class PredictionRun(Base):
    """
    Persisted forecast / simulation run for audit and UI cache.
    """
    __tablename__ = "prediction_runs"

    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    category = Column(String(100), nullable=True, index=True)
    run_type = Column(String(64), nullable=False, default="category_growth")
    source = Column(SQLEnum(PredictionSourceEnum), default=PredictionSourceEnum.SIMULATION, nullable=False)
    params_json = Column(JSON, nullable=True)
    results_json = Column(JSON, nullable=True)
    model_version = Column(String(32), nullable=True)

    def __repr__(self):
        return f"<PredictionRun(type={self.run_type}, category={self.category}, source={self.source})>"


class DataSnapshot(Base):
    """
    Stores complete data snapshots for backup and historical analysis.

    Attributes:
        id: Primary key
        snapshot_date: Date of the snapshot (unique)
        apps_count: Number of apps in snapshot
        data_json: JSON representation of snapshot data
        created_at: Record creation timestamp
    """
    __tablename__ = "data_snapshots"

    id = Column(Integer, primary_key=True)
    snapshot_date = Column(Date, unique=True, nullable=False, index=True)
    apps_count = Column(Integer, default=0)
    data_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<DataSnapshot(date={self.snapshot_date}, apps_count={self.apps_count})>"


# Index creation for better query performance
class IndexDefinitions:
    """Collection of important database indices"""

    INDICES = [
        # Apps table indices
        Index("idx_apps_name", App.name),
        Index("idx_apps_category", App.category),
        Index("idx_apps_rating", App.rating),

        # AppMetric indices
        Index("idx_app_metrics_date", AppMetric.date),
        Index("idx_app_metrics_app_id", AppMetric.app_id),

        # DailyMetric indices
        Index("idx_daily_metrics_date", DailyMetric.date),

        # DataSnapshot indices
        Index("idx_snapshots_date", DataSnapshot.snapshot_date),
    ]
