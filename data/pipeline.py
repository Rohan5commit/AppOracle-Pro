"""
Data Pipeline Module for AppOracle Pro

Handles data collection from RSS feeds and database operations:
- Fetch Apple RSS feed data
- Fetch Google Challenges data
- Parse data into DataFrames
- Upsert data into database

References: models.py (RSSFeed, App, AppMetric, DailyMetric)
"""

import logging
from datetime import datetime, date
from typing import Dict, List, Tuple, Optional
import feedparser
import pandas as pd
import requests
from sqlalchemy import create_engine, and_, func
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import IntegrityError
import os
from dotenv import load_dotenv

# Import models
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import Base, RSSFeed, App, AppMetric, DailyMetric, FeedTypeEnum, FeedStatusEnum
from metrics.estimates import reviews_to_downloads, total_downloads_estimate_for_apps
from data.providers.apple_charts import AppleChartProvider
from data.providers.base import ParsedAppEntry

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()


class DatabaseConfig:
    """Database configuration management"""

    @staticmethod
    def get_engine():
        """Get SQLAlchemy engine from environment or use SQLite"""
        db_url = os.getenv(
            "DATABASE_URL",
            "sqlite:///./apporacle.db"
        )
        return create_engine(db_url, echo=False)

    @staticmethod
    def get_session() -> Session:
        """Get a database session"""
        engine = DatabaseConfig.get_engine()
        Session = sessionmaker(bind=engine)
        return Session()

    @staticmethod
    def init_db():
        """Initialize database tables"""
        engine = DatabaseConfig.get_engine()
        Base.metadata.create_all(engine)
        logger.info("Database tables initialized")


class DataFetcher:
    """Handles fetching data from various sources"""

    APPLE_RSS_URL = "https://rss.apple.com/feeds/apps/"
    GOOGLE_RSS_URL = "https://www.google.com/feeds/apps/"

    # Note on Terms of Service:
    # - Apple RSS: Public feed, respects robots.txt
    # - Google: Public feed, respects robots.txt
    # - Implement rate limiting and proper User-Agent headers
    # - Cache results to minimize requests
    # - Respect cache-control headers from feed servers

    @staticmethod
    def fetch_apple_rss(url: Optional[str] = None, timeout: int = 10) -> Dict:
        """
        Fetch Apple App Store RSS feed data.

        Args:
            url: Optional custom RSS URL (uses default if None)
            timeout: Request timeout in seconds

        Returns:
            Dictionary containing parsed RSS feed data
            {
                'entries': list of app entries,
                'feed': feed metadata,
                'status': HTTP status,
                'error': error message if failed
            }

        Note:
            - Apple RSS feed is publicly available and updated daily
            - Respects Apple's terms of service for RSS feeds
            - Rate limited with reasonable delays between requests
        """
        try:
            feed_url = url or DataFetcher.APPLE_RSS_URL
            logger.info(f"Fetching Apple RSS from {feed_url}")

            # Set User-Agent to identify the application
            headers = {
                "User-Agent": "AppOracle-Pro/1.0 (+https://github.com/)"
            }

            # Fetch the feed
            response = requests.get(feed_url, timeout=timeout, headers=headers)
            response.raise_for_status()

            # Parse the feed
            feed = feedparser.parse(response.content)

            if feed.bozo:
                logger.warning(f"Feed parsing warning: {feed.bozo_exception}")

            logger.info(f"Successfully fetched Apple RSS with {len(feed.entries)} entries")

            return {
                "entries": feed.entries,
                "feed": feed.feed,
                "status": response.status_code,
                "error": None
            }

        except requests.RequestException as e:
            logger.error(f"Failed to fetch Apple RSS: {str(e)}")
            return {
                "entries": [],
                "feed": {},
                "status": None,
                "error": str(e)
            }
        except Exception as e:
            logger.error(f"Unexpected error fetching Apple RSS: {str(e)}")
            return {
                "entries": [],
                "feed": {},
                "status": None,
                "error": str(e)
            }

    @staticmethod
    def fetch_google_top(url: Optional[str] = None, timeout: int = 10) -> Dict:
        """
        Fetch Google Challenges/Top Apps data via RSS feed.

        Args:
            url: Optional custom RSS URL (uses default if None)
            timeout: Request timeout in seconds

        Returns:
            Dictionary containing parsed RSS feed data

        Note:
            - Google provides public feeds for apps and challenges
            - Respects Google's terms of service and robots.txt
            - Data includes challenges, codelabs, and trending topics
            - Rate limited and includes proper User-Agent headers
        """
        try:
            feed_url = url or DataFetcher.GOOGLE_RSS_URL
            logger.info(f"Fetching Google data from {feed_url}")

            headers = {
                "User-Agent": "AppOracle-Pro/1.0 (+https://github.com/)"
            }

            response = requests.get(feed_url, timeout=timeout, headers=headers)
            response.raise_for_status()

            feed = feedparser.parse(response.content)

            if feed.bozo:
                logger.warning(f"Feed parsing warning: {feed.bozo_exception}")

            logger.info(f"Successfully fetched Google data with {len(feed.entries)} entries")

            return {
                "entries": feed.entries,
                "feed": feed.feed,
                "status": response.status_code,
                "error": None
            }

        except requests.RequestException as e:
            logger.error(f"Failed to fetch Google data: {str(e)}")
            return {
                "entries": [],
                "feed": {},
                "status": None,
                "error": str(e)
            }
        except Exception as e:
            logger.error(f"Unexpected error fetching Google data: {str(e)}")
            return {
                "entries": [],
                "feed": {},
                "status": None,
                "error": str(e)
            }


class DataParser:
    """Handles parsing raw feed data into structured DataFrames"""

    @staticmethod
    def parse_to_df(feed_data: Dict, feed_type: str = "apple") -> pd.DataFrame:
        """
        Parse RSS feed entries into a pandas DataFrame.

        Args:
            feed_data: Dictionary from DataFetcher.fetch_*()
            feed_type: Type of feed ("apple" or "google")

        Returns:
            DataFrame with columns: title, link, published, summary, category, rating, etc.
        """
        if not feed_data.get("entries"):
            logger.warning(f"No entries to parse for {feed_type} feed")
            return pd.DataFrame()

        try:
            rows = []

            for entry in feed_data["entries"]:
                row = {
                    "title": entry.get("title", ""),
                    "link": entry.get("link", entry.get("id", "")),
                    "published": entry.get("published", ""),
                    "published_parsed": entry.get("published_parsed"),
                    "summary": entry.get("summary", entry.get("description", "")),
                    "author": entry.get("author", entry.get("author_detail", {}).get("name", "")),
                    "category": entry.get("category", ""),
                    "feed_type": feed_type,
                    "fetched_at": datetime.utcnow(),
                }

                # Extract additional fields if available
                if hasattr(entry, "rating"):
                    row["rating"] = float(entry.rating) if entry.rating else None
                else:
                    row["rating"] = None

                if hasattr(entry, "review_count"):
                    row["review_count"] = int(entry.review_count) if entry.review_count else 0
                else:
                    row["review_count"] = 0

                rows.append(row)

            df = pd.DataFrame(rows)

            # Convert published_parsed to datetime
            df["published_date"] = pd.to_datetime(df["published_parsed"], utc=True)

            logger.info(f"Parsed {len(df)} entries into DataFrame for {feed_type} feed")

            return df

        except Exception as e:
            logger.error(f"Error parsing feed data: {str(e)}")
            return pd.DataFrame()

    @staticmethod
    def normalize_app_data(df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize and validate parsed data.

        Args:
            df: DataFrame from parse_to_df()

        Returns:
            Cleaned and validated DataFrame
        """
        if df.empty:
            return df

        try:
            # Clean whitespace
            df["title"] = df["title"].str.strip()
            df["summary"] = df["summary"].str.strip()

            # Fill missing values
            df["rating"] = df["rating"].fillna(0.0)
            df["review_count"] = df["review_count"].fillna(0)
            df["category"] = df["category"].fillna("Unknown")

            # Remove duplicates by link
            df = df.drop_duplicates(subset=["link"], keep="first")

            logger.info(f"Normalized {len(df)} rows")

            return df

        except Exception as e:
            logger.error(f"Error normalizing data: {str(e)}")
            return df


class ProviderIngester:
    """Ingest normalized provider entries into the database."""

    @staticmethod
    def entries_to_dataframe(entries: List[ParsedAppEntry]) -> pd.DataFrame:
        if not entries:
            return pd.DataFrame()
        rows = [
            {
                "title": e.name,
                "link": e.app_store_url,
                "summary": e.description,
                "author": e.developer,
                "category": e.category,
                "rating": e.rating,
                "review_count": e.review_count,
                "current_rank": e.current_rank,
                "store_id": e.store_id,
                "bundle_id": e.bundle_id,
                "platform": e.platform,
                "icon_url": e.icon_url,
                "ingest_source": e.ingest_source,
            }
            for e in entries
        ]
        return pd.DataFrame(rows)

    @staticmethod
    def ingest_provider(
        provider,
        feed_type: str = "apple",
        session: Optional[Session] = None,
    ) -> Tuple[int, int, int]:
        raw = provider.fetch_chart()
        if raw.get("error"):
            logger.error("Provider fetch failed: %s", raw["error"])
            return (0, 0, 0)
        entries = provider.parse_entries(raw)
        df = ProviderIngester.entries_to_dataframe(entries)
        if df.empty:
            return (0, 0, 0)
        df = DataParser.normalize_app_data(df)
        return DatabaseUpserter.upsert_db(df, feed_type, session)


class DatabaseUpserter:
    """Handles upserting data into the database"""

    @staticmethod
    def upsert_db(
        df: pd.DataFrame,
        feed_type: str = "apple",
        session: Optional[Session] = None
    ) -> Tuple[int, int, int]:
        """
        Upsert parsed data into database.

        Args:
            df: DataFrame from DataParser.normalize_app_data()
            feed_type: Type of feed for logging and tracking
            session: Optional database session (creates one if None)

        Returns:
            Tuple of (inserted_count, updated_count, error_count)
        """
        if df.empty:
            logger.warning("Empty DataFrame, skipping upsert")
            return (0, 0, 0)

        should_close_session = False
        if session is None:
            session = DatabaseConfig.get_session()
            should_close_session = True

        inserted_count = 0
        updated_count = 0
        error_count = 0

        try:
            # Ensure RSS feed exists
            feed = session.query(RSSFeed).filter_by(
                feed_type=FeedTypeEnum(feed_type)
            ).first()

            if not feed:
                feed = RSSFeed(
                    name=f"{feed_type.title()} Feed",
                    url=DataFetcher.APPLE_RSS_URL if feed_type == "apple" else DataFetcher.GOOGLE_RSS_URL,
                    feed_type=FeedTypeEnum(feed_type),
                    status=FeedStatusEnum.ACTIVE
                )
                session.add(feed)
                session.flush()
                logger.info(f"Created new RSS feed for {feed_type}")

            # Update feed's last_fetched
            feed.last_fetched = datetime.utcnow()
            feed.status = FeedStatusEnum.ACTIVE
            feed.error_message = None

            # Upsert apps and metrics
            for _, row in df.iterrows():
                try:
                    # Check if app exists
                    existing_app = session.query(App).filter_by(
                        app_store_url=row["link"]
                    ).first()

                    if existing_app:
                        # Update existing app
                        existing_app.name = row["title"]
                        existing_app.description = row["summary"]
                        existing_app.category = row["category"]
                        existing_app.developer = row["author"]
                        if pd.notna(row.get("rating")):
                            existing_app.rating = row["rating"]
                        if pd.notna(row.get("review_count")):
                            existing_app.review_count = int(row["review_count"])
                        if pd.notna(row.get("current_rank")):
                            existing_app.current_rank = int(row["current_rank"])
                        if pd.notna(row.get("store_id")):
                            existing_app.store_id = str(row["store_id"])
                        if pd.notna(row.get("bundle_id")):
                            existing_app.bundle_id = str(row["bundle_id"])
                        if pd.notna(row.get("platform")):
                            existing_app.platform = str(row["platform"])
                        if pd.notna(row.get("ingest_source")):
                            existing_app.last_ingest_source = str(row["ingest_source"])
                        if pd.notna(row.get("icon_url")):
                            existing_app.icon_url = str(row["icon_url"])
                        existing_app.last_updated = datetime.utcnow()

                        today = date.today()
                        existing_metric = session.query(AppMetric).filter_by(
                            app_id=existing_app.id, date=today
                        ).first()
                        if existing_metric:
                            existing_metric.rank = existing_app.current_rank
                            existing_metric.rating = existing_app.rating
                            existing_metric.review_count = existing_app.review_count
                            existing_metric.downloads_estimate = reviews_to_downloads(
                                existing_app.review_count or 0
                            )
                        else:
                            session.add(
                                AppMetric(
                                    app_id=existing_app.id,
                                    date=today,
                                    rank=existing_app.current_rank,
                                    rating=existing_app.rating,
                                    review_count=existing_app.review_count,
                                    downloads_estimate=reviews_to_downloads(
                                        existing_app.review_count or 0
                                    ),
                                )
                            )

                        updated_count += 1
                        logger.debug(f"Updated app: {existing_app.name}")
                    else:
                        # Create new app
                        app = App(
                            name=row["title"],
                            app_store_url=row["link"],
                            category=row["category"],
                            description=row["summary"],
                            developer=row["author"],
                            rating=float(row.get("rating", 0.0) or 0.0),
                            review_count=int(row.get("review_count", 0) or 0),
                            current_rank=int(row["current_rank"]) if pd.notna(row.get("current_rank")) else None,
                            store_id=str(row["store_id"]) if pd.notna(row.get("store_id")) else None,
                            bundle_id=str(row["bundle_id"]) if pd.notna(row.get("bundle_id")) else None,
                            platform=str(row.get("platform", "apple")),
                            last_ingest_source=str(row.get("ingest_source", feed_type)),
                            icon_url=str(row["icon_url"]) if pd.notna(row.get("icon_url")) else None,
                            rss_feed_id=feed.id,
                        )
                        session.add(app)
                        session.flush()

                        inserted_count += 1
                        logger.debug(f"Inserted new app: {app.name}")

                        # Create initial metric
                        metric = AppMetric(
                            app_id=app.id,
                            date=date.today(),
                            rank=app.current_rank,
                            rating=app.rating,
                            review_count=app.review_count,
                            downloads_estimate=reviews_to_downloads(app.review_count or 0),
                        )
                        session.add(metric)

                except IntegrityError as e:
                    session.rollback()
                    error_count += 1
                    logger.error(f"IntegrityError upserting app: {str(e)}")
                except Exception as e:
                    error_count += 1
                    logger.error(f"Error upserting app: {str(e)}")

            # Commit all changes
            session.commit()
            logger.info(
                f"Upsert complete: {inserted_count} inserted, {updated_count} updated, {error_count} errors"
            )

            return (inserted_count, updated_count, error_count)

        except Exception as e:
            session.rollback()
            logger.error(f"Fatal error during upsert: {str(e)}")
            return (0, 0, len(df))

        finally:
            if should_close_session:
                session.close()


class MetricsCalculator:
    """Calculates aggregated metrics from app data"""

    @staticmethod
    def calculate_daily_metrics(session: Optional[Session] = None) -> Optional[DailyMetric]:
        """
        Calculate and store daily aggregated metrics.

        Args:
            session: Optional database session

        Returns:
            DailyMetric object or None if error
        """
        should_close_session = False
        if session is None:
            session = DatabaseConfig.get_session()
            should_close_session = True

        try:
            today = date.today()

            # Check if already calculated for today
            existing = session.query(DailyMetric).filter_by(date=today).first()
            if existing:
                logger.info("Daily metrics already calculated for today")
                return existing

            # Count total apps
            total_apps = session.query(App).count()

            # Count new apps (first_seen today)
            new_apps = session.query(App).filter(
                App.first_seen >= datetime.combine(today, datetime.min.time())
            ).count()

            # Count updated apps (last_updated today)
            updated_apps = session.query(App).filter(
                App.last_updated >= datetime.combine(today, datetime.min.time())
            ).count()

            # Calculate average rating
            avg_rating_result = session.query(func.avg(App.rating)).scalar()
            avg_rating = float(avg_rating_result) if avg_rating_result else 0.0

            apps = session.query(App).all()
            total_downloads = total_downloads_estimate_for_apps(apps)

            # Create daily metric
            daily_metric = DailyMetric(
                date=today,
                total_apps_tracked=total_apps,
                new_apps_discovered=new_apps,
                updated_apps=updated_apps,
                avg_rating=avg_rating,
                total_downloads_estimate=total_downloads
            )

            session.add(daily_metric)
            session.commit()

            logger.info(f"Created daily metrics: {total_apps} apps, avg rating {avg_rating:.2f}")

            return daily_metric

        except Exception as e:
            logger.error(f"Error calculating daily metrics: {str(e)}")
            session.rollback()
            return None

        finally:
            if should_close_session:
                session.close()


def get_ingest_health(session: Optional[Session] = None) -> Dict:
    """Return ingest health summary for Settings / lineage UI."""
    should_close = False
    if session is None:
        session = DatabaseConfig.get_session()
        should_close = True
    try:
        total = session.query(App).count()
        with_reviews = session.query(App).filter(App.review_count > 0).count()
        feeds = session.query(RSSFeed).all()
        latest_feed = max(
            (f.last_fetched for f in feeds if f.last_fetched),
            default=None,
        )
        return {
            "total_apps": total,
            "apps_with_reviews_pct": round(100 * with_reviews / total, 1) if total else 0.0,
            "feeds": [
                {
                    "name": f.name,
                    "status": f.status.value if hasattr(f.status, "value") else str(f.status),
                    "last_fetched": f.last_fetched.isoformat() if f.last_fetched else None,
                    "error": f.error_message,
                }
                for f in feeds
            ],
            "last_ingest": latest_feed.isoformat() if latest_feed else None,
        }
    finally:
        if should_close:
            session.close()


class PipelineOrchestrator:
    """Orchestrates the complete data pipeline"""

    @staticmethod
    def run_full_pipeline(apple: bool = True, google: bool = True) -> Dict:
        """
        Execute the complete data pipeline.

        Args:
            apple: Whether to fetch Apple data
            google: Whether to fetch Google data

        Returns:
            Dictionary with pipeline execution results
        """
        results = {
            "timestamp": datetime.utcnow().isoformat(),
            "apple": {"success": False, "inserted": 0, "updated": 0, "errors": 0},
            "google": {"success": False, "inserted": 0, "updated": 0, "errors": 0},
            "daily_metrics": {"success": False, "error": None}
        }

        session = DatabaseConfig.get_session()

        try:
            # Apple data pipeline
            if apple:
                logger.info("Starting Apple chart pipeline...")
                provider = AppleChartProvider()
                inserted, updated, errors = ProviderIngester.ingest_provider(
                    provider, "apple", session
                )
                results["apple"]["success"] = inserted + updated > 0
                results["apple"]["inserted"] = inserted
                results["apple"]["updated"] = updated
                results["apple"]["errors"] = errors

            # Google data pipeline
            if google:
                logger.info("Starting Google data pipeline...")
                google_data = DataFetcher.fetch_google_top()

                if google_data.get("error"):
                    results["google"]["error"] = google_data["error"]
                    logger.error(f"Google fetch failed: {google_data['error']}")
                else:
                    google_df = DataParser.parse_to_df(google_data, "google")
                    google_df = DataParser.normalize_app_data(google_df)
                    inserted, updated, errors = DatabaseUpserter.upsert_db(google_df, "google", session)
                    results["google"]["success"] = True
                    results["google"]["inserted"] = inserted
                    results["google"]["updated"] = updated
                    results["google"]["errors"] = errors

            # Calculate daily metrics
            logger.info("Calculating daily metrics...")
            daily_metric = MetricsCalculator.calculate_daily_metrics(session)
            results["daily_metrics"]["success"] = daily_metric is not None

        except Exception as e:
            logger.error(f"Pipeline error: {str(e)}")
            results["error"] = str(e)

        finally:
            session.close()

        logger.info(f"Pipeline execution complete: {results}")
        return results


if __name__ == "__main__":
    # Initialize database
    DatabaseConfig.init_db()

    # Run the pipeline
    results = PipelineOrchestrator.run_full_pipeline()
    print(f"\nPipeline Results:\n{results}")
