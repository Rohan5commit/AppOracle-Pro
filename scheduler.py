"""
APScheduler Task Scheduler for AppOracle Pro

Manages scheduled jobs:
- Daily data pipeline execution
- Daily metrics calculation
- Periodic data snapshots
- Feed status monitoring

References: data/pipeline.py
"""

import logging
from datetime import datetime, time
from typing import Optional, Callable, Any
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import os
from dotenv import load_dotenv

# Import pipeline
from data.pipeline import (
    PipelineOrchestrator,
    DatabaseConfig,
    MetricsCalculator,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()


class SchedulerManager:
    """Manages APScheduler instance and job scheduling"""

    _instance = None
    _scheduler: Optional[BackgroundScheduler] = None

    def __new__(cls):
        """Singleton pattern to ensure only one scheduler instance"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize scheduler"""
        if self._scheduler is None:
            self._scheduler = BackgroundScheduler()
            logger.info("Initialized BackgroundScheduler")

    def start(self):
        """Start the scheduler"""
        if self._scheduler and not self._scheduler.running:
            self._scheduler.start()
            logger.info("Scheduler started")

    def shutdown(self):
        """Shutdown the scheduler"""
        if self._scheduler and self._scheduler.running:
            self._scheduler.shutdown()
            logger.info("Scheduler shutdown")

    def get_scheduler(self) -> BackgroundScheduler:
        """Get the scheduler instance"""
        return self._scheduler

    def is_running(self) -> bool:
        """Check if scheduler is running"""
        return self._scheduler.running if self._scheduler else False

    def add_job(
        self,
        func: Callable,
        trigger: Any,
        job_id: str,
        name: str,
        replace_existing: bool = True,
        **kwargs
    ):
        """
        Add a job to the scheduler.

        Args:
            func: Function to execute
            trigger: APScheduler trigger (CronTrigger, IntervalTrigger, etc.)
            job_id: Unique job identifier
            name: Human-readable job name
            replace_existing: Replace job if it already exists
            **kwargs: Additional arguments to pass to the function
        """
        try:
            self._scheduler.add_job(
                func,
                trigger=trigger,
                id=job_id,
                name=name,
                replace_existing=replace_existing,
                kwargs=kwargs,
                misfire_grace_time=60
            )
            logger.info(f"Added job '{name}' with ID '{job_id}'")
        except Exception as e:
            logger.error(f"Error adding job '{job_id}': {str(e)}")

    def remove_job(self, job_id: str):
        """Remove a job from the scheduler"""
        try:
            self._scheduler.remove_job(job_id)
            logger.info(f"Removed job '{job_id}'")
        except Exception as e:
            logger.error(f"Error removing job '{job_id}': {str(e)}")

    def get_jobs(self):
        """Get all scheduled jobs"""
        return self._scheduler.get_jobs() if self._scheduler else []

    def list_jobs(self) -> str:
        """Get formatted list of all jobs"""
        jobs = self.get_jobs()
        if not jobs:
            return "No jobs scheduled"

        job_list = "\n".join([
            f"  - [{job.id}] {job.name} - Next run: {job.next_run_time}"
            for job in jobs
        ])
        return f"Scheduled jobs:\n{job_list}"


class JobHandlers:
    """Handler functions for scheduled jobs"""

    @staticmethod
    def run_daily_pipeline():
        """Execute the daily data pipeline"""
        logger.info("=" * 50)
        logger.info("Starting scheduled daily pipeline...")
        logger.info("=" * 50)

        try:
            results = PipelineOrchestrator.run_full_pipeline(apple=True, google=True)

            # Log results
            logger.info("Pipeline execution completed successfully")
            logger.info(f"Apple - Inserted: {results['apple'].get('inserted', 0)}, "
                       f"Updated: {results['apple'].get('updated', 0)}, "
                       f"Errors: {results['apple'].get('errors', 0)}")
            logger.info(f"Google - Inserted: {results['google'].get('inserted', 0)}, "
                       f"Updated: {results['google'].get('updated', 0)}, "
                       f"Errors: {results['google'].get('errors', 0)}")

            return results

        except Exception as e:
            logger.error(f"Daily pipeline failed: {str(e)}")
            return {"error": str(e)}

    @staticmethod
    def create_data_snapshot():
        """Create a data snapshot for backup (idempotent - only creates one per day)"""
        logger.info("Creating data snapshot...")

        try:
            session = DatabaseConfig.get_session()

            # Get all apps data as JSON
            from models import App, AppMetric, DataSnapshot
            import json
            from datetime import date
            from sqlalchemy import func

            # Check if snapshot already exists for today (idempotent)
            today = date.today()
            existing_snapshot = session.query(DataSnapshot).filter(
                func.date(DataSnapshot.created_at) == today
            ).first()

            if existing_snapshot:
                logger.info(f"Snapshot already exists for {today}, skipping creation")
                session.close()
                return True

            apps = session.query(App).all()
            apps_data = [
                {
                    "id": app.id,
                    "name": app.name,
                    "category": app.category,
                    "rating": app.rating,
                    "review_count": app.review_count
                }
                for app in apps
            ]

            snapshot = DataSnapshot(
                snapshot_date=today,
                apps_count=len(apps_data),
                data_json={"apps": apps_data}
            )

            session.add(snapshot)
            session.commit()
            session.close()

            logger.info(f"Data snapshot created with {len(apps_data)} apps")

            return True

        except Exception as e:
            logger.error(f"Snapshot creation failed: {str(e)}")
            return False

    @staticmethod
    def check_feed_status():
        """HTTP probe feeds and mark stale/error status."""
        import requests
        from datetime import timedelta
        from models import RSSFeed, FeedStatusEnum

        logger.info("Checking RSS feed status...")
        status_report = {}

        try:
            session = DatabaseConfig.get_session()
            feeds = session.query(RSSFeed).all()
            now = datetime.utcnow()
            stale_hours = int(os.getenv("FEED_STALE_HOURS", "6"))

            for feed in feeds:
                probe_error = None
                try:
                    headers = {"User-Agent": "AppOracle-Pro/1.0"}
                    resp = requests.head(feed.url, timeout=10, headers=headers, allow_redirects=True)
                    if resp.status_code >= 400:
                        probe_error = f"HTTP {resp.status_code}"
                except Exception as e:
                    probe_error = str(e)

                if probe_error:
                    feed.status = FeedStatusEnum.ERROR
                    feed.error_message = probe_error
                elif feed.last_fetched and (now - feed.last_fetched) > timedelta(hours=stale_hours):
                    feed.status = FeedStatusEnum.ERROR
                    feed.error_message = f"Stale: last fetched > {stale_hours}h ago"
                elif feed.last_fetched:
                    feed.status = FeedStatusEnum.ACTIVE
                    feed.error_message = None

                status_report[feed.name] = {
                    "status": feed.status.value if hasattr(feed.status, "value") else str(feed.status),
                    "last_fetched": feed.last_fetched.isoformat() if feed.last_fetched else None,
                    "error": feed.error_message,
                }

            session.commit()
            session.close()
            logger.info("Feed status: %s", status_report)
            return status_report

        except Exception as e:
            logger.error("Feed status check failed: %s", e)
            return {}

    @staticmethod
    def generate_ai_predictions():
        """Generate AI predictions for emerging app opportunities"""
        logger.info("Generating AI predictions...")

        try:
            # Import here to avoid circular dependencies
            from ai_simulations import predict_top_builds
            from data.pipeline import DatabaseConfig
            from models import App

            session = DatabaseConfig.get_session()

            # Get category metrics
            apps = session.query(App).all()
            categories = {}

            for app in apps:
                cat = app.category or "Unknown"
                if cat not in categories:
                    categories[cat] = {
                        "name": cat,
                        "app_count": 0,
                        "avg_rating": 0,
                        "total_reviews": 0
                    }
                categories[cat]["app_count"] += 1
                categories[cat]["avg_rating"] += app.rating
                categories[cat]["total_reviews"] += app.review_count

            # Calculate averages
            category_list = []
            for cat_data in categories.values():
                if cat_data["app_count"] > 0:
                    cat_data["avg_rating"] /= cat_data["app_count"]
                    category_list.append(cat_data)

            from metrics.simulation import simulate_all_categories, persist_prediction_run
            from models import PredictionRun, PredictionSourceEnum

            sim_results = simulate_all_categories(session)
            for r in sim_results:
                if r.get("status") == "ok":
                    persist_prediction_run(session, r, source="simulation")

            predictions = predict_top_builds(
                sorted(category_list, key=lambda x: x["app_count"], reverse=True)[:10],
                simulation_results=sim_results,
            )

            session.add(
                PredictionRun(
                    category=None,
                    run_type="top_builds",
                    source=PredictionSourceEnum.GROK
                    if os.getenv("GROK_API_KEY")
                    else PredictionSourceEnum.MOCK,
                    results_json={"builds": predictions},
                    model_version="v1.0",
                )
            )
            session.commit()
            session.close()

            logger.info("Generated %s app build predictions", len(predictions))
            return {"predictions_count": len(predictions), "status": "success"}

        except Exception as e:
            logger.error(f"AI prediction generation failed: {str(e)}")
            return {"status": "error", "error": str(e)}


class DefaultJobs:
    """Default job configurations"""

    # Daily pipeline at 2 AM UTC
    DAILY_PIPELINE = {
        "func": JobHandlers.run_daily_pipeline,
        "trigger": CronTrigger(hour=2, minute=0),
        "id": "daily_pipeline",
        "name": "Daily Data Pipeline"
    }

    # Weekly snapshot every Sunday at 3 AM UTC
    WEEKLY_SNAPSHOT = {
        "func": JobHandlers.create_data_snapshot,
        "trigger": CronTrigger(day_of_week="sun", hour=3, minute=0),
        "id": "weekly_snapshot",
        "name": "Weekly Data Snapshot"
    }

    # Feed status check every 6 hours
    FEED_STATUS_CHECK = {
        "func": JobHandlers.check_feed_status,
        "trigger": IntervalTrigger(hours=6),
        "id": "feed_status_check",
        "name": "RSS Feed Status Check"
    }

    # AI predictions generation - Weekly on Monday at 4 AM UTC
    AI_PREDICTIONS = {
        "func": JobHandlers.generate_ai_predictions,
        "trigger": CronTrigger(day_of_week="mon", hour=4, minute=0),
        "id": "ai_predictions",
        "name": "Weekly AI Predictions"
    }

    @classmethod
    def get_all(cls):
        """Get all default job configurations"""
        return [
            cls.DAILY_PIPELINE,
            cls.WEEKLY_SNAPSHOT,
            cls.FEED_STATUS_CHECK,
            cls.AI_PREDICTIONS
        ]


def setup_default_jobs():
    """Setup all default scheduled jobs"""
    scheduler = SchedulerManager()

    for job_config in DefaultJobs.get_all():
        scheduler.add_job(
            func=job_config["func"],
            trigger=job_config["trigger"],
            job_id=job_config["id"],
            name=job_config["name"]
        )

    logger.info(f"Default jobs configured:\n{scheduler.list_jobs()}")


def get_scheduler() -> SchedulerManager:
    """Get the scheduler instance (singleton)"""
    return SchedulerManager()


def start_scheduler():
    """Start the scheduler with default jobs"""
    scheduler = SchedulerManager()

    if not scheduler.is_running():
        setup_default_jobs()
        scheduler.start()
        logger.info("Scheduler started with default jobs")
    else:
        logger.info("Scheduler already running")

    return scheduler


def stop_scheduler():
    """Stop the scheduler"""
    scheduler = SchedulerManager()
    scheduler.shutdown()


if __name__ == "__main__":
    # Test scheduler setup
    logger.info("Setting up scheduler for testing...")
    start_scheduler()

    scheduler = get_scheduler()
    print(scheduler.list_jobs())

    # Keep the scheduler running
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        stop_scheduler()
