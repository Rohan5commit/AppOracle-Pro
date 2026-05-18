"""
Seed demo data for local development and empty databases.
"""

from __future__ import annotations

import logging
import random
from datetime import date, datetime, timedelta

from data.pipeline import DatabaseConfig, MetricsCalculator
from metrics.estimates import reviews_to_downloads, total_downloads_estimate_for_apps
from models import App, AppMetric, DailyMetric, FeedTypeEnum, FeedStatusEnum, RSSFeed

logger = logging.getLogger(__name__)

DEMO_APPS = [
    ("FocusFlow", "Productivity", "Northstar Labs", 4.8, 12400, 3),
    ("Pixel Quest", "Games", "Arcade Forge", 4.6, 89000, 12),
    ("CalmPath", "Health & Fitness", "Wellness Co", 4.7, 45200, 8),
    ("Budget Buddy", "Finance", "MoneyMind", 4.5, 23100, 15),
    ("LearnLoop", "Education", "StudyStack", 4.4, 18700, 22),
    ("ShopSmart", "Shopping", "Retail Pulse", 4.3, 56000, 18),
    ("TravelMate", "Travel", "Wander Apps", 4.6, 31200, 9),
    ("PhotoCraft", "Photo & Video", "Lens Studio", 4.7, 67800, 5),
    ("NewsBrief", "News", "Daily Wire Apps", 4.2, 9800, 45),
    ("FitSprint", "Health & Fitness", "Active Labs", 4.5, 72100, 7),
    ("CodePad", "Developer Tools", "DevNest", 4.9, 15600, 2),
    ("Recipe Box", "Food & Drink", "Kitchen Digital", 4.6, 28900, 14),
    ("MusicMix", "Music", "SoundWave", 4.4, 103400, 4),
    ("TaskHive", "Productivity", "Northstar Labs", 4.5, 8900, 28),
    ("Star Runner", "Games", "Arcade Forge", 4.3, 145000, 25),
    ("Meditate Now", "Health & Fitness", "Wellness Co", 4.8, 33400, 11),
    ("InvestIQ", "Finance", "MoneyMind", 4.6, 41200, 6),
    ("Language Lab", "Education", "StudyStack", 4.7, 25600, 19),
    ("Deal Hunter", "Shopping", "Retail Pulse", 4.1, 19800, 33),
    ("City Guide", "Travel", "Wander Apps", 4.5, 12700, 31),
    ("Clip Editor", "Photo & Video", "Lens Studio", 4.4, 44300, 16),
    ("Sports Pulse", "Sports", "Arena Digital", 4.3, 38700, 20),
    ("Podcast Hub", "Music", "SoundWave", 4.6, 22100, 13),
    ("Habit Grid", "Productivity", "Routine Apps", 4.7, 7600, 38),
    ("Puzzle Realm", "Games", "MindPlay", 4.5, 51200, 17),
    ("Yoga Flow", "Health & Fitness", "Routine Apps", 4.8, 19800, 10),
    ("Tax Helper", "Finance", "Ledger Soft", 4.2, 6400, 52),
    ("Math Tutor", "Education", "EduSpark", 4.6, 9200, 41),
    ("Style Match", "Shopping", "Fashion Tech", 4.4, 17300, 27),
    ("Trail Map", "Travel", "Outdoor Apps", 4.7, 11400, 24),
]


def seed_demo_data(force: bool = False) -> dict:
    """
    Populate the database with demo apps, metrics, and daily aggregates.

    Returns:
        Summary dict with counts of created records.
    """
    DatabaseConfig.init_db()
    session = DatabaseConfig.get_session()
    created = {"apps": 0, "metrics": 0, "daily_metrics": 0, "feeds": 0}

    try:
        if session.query(App).count() > 0 and not force:
            logger.info("Database already has apps; skipping seed (use force=True to replace).")
            return {"skipped": True, "apps": session.query(App).count()}

        if force:
            session.query(AppMetric).delete()
            session.query(DailyMetric).delete()
            session.query(App).delete()
            session.query(RSSFeed).delete()
            session.commit()

        feed = session.query(RSSFeed).filter_by(name="Demo Apple Feed").first()
        if not feed:
            feed = RSSFeed(
                name="Demo Apple Feed",
                url="https://rss.apple.com/feeds/apps/",
                feed_type=FeedTypeEnum.APPLE,
                status=FeedStatusEnum.ACTIVE,
            )
            session.add(feed)
            session.flush()
            created["feeds"] = 1

        today = date.today()
        for idx, (name, category, developer, rating, reviews, rank) in enumerate(DEMO_APPS, start=1):
            app = App(
                name=name,
                category=category,
                description=f"Demo app: {name}",
                developer=developer,
                app_store_url=f"https://apps.apple.com/app/demo-{idx}",
                rating=rating,
                review_count=reviews,
                current_rank=rank,
                rss_feed_id=feed.id,
                first_seen=datetime.utcnow() - timedelta(days=random.randint(30, 400)),
            )
            session.add(app)
            created["apps"] += 1

        session.flush()

        apps = session.query(App).all()
        for app in apps:
            for days_ago in range(30, -1, -3):
                metric_date = today - timedelta(days=days_ago)
                drift = random.uniform(-0.1, 0.1)
                session.add(
                    AppMetric(
                        app_id=app.id,
                        date=metric_date,
                        rank=max(1, (app.current_rank or 50) + random.randint(-5, 5)),
                        rating=min(5.0, max(1.0, (app.rating or 4.0) + drift)),
                        review_count=max(0, (app.review_count or 0) - days_ago * random.randint(10, 50)),
                        downloads_estimate=reviews_to_downloads(
                            max(0, (app.review_count or 0) - days_ago * random.randint(10, 50))
                        ),
                    )
                )
                created["metrics"] += 1

        for days_ago in range(29, -1, -1):
            metric_date = today - timedelta(days=days_ago)
            if session.query(DailyMetric).filter_by(date=metric_date).first():
                continue
            total = len(apps)
            session.add(
                DailyMetric(
                    date=metric_date,
                    total_apps_tracked=max(1, total - days_ago // 3),
                    new_apps_discovered=random.randint(0, 3),
                    updated_apps=random.randint(5, 20),
                    avg_rating=round(sum(a.rating or 0 for a in apps) / total, 2),
                    total_downloads_estimate=total_downloads_estimate_for_apps(apps),
                )
            )
            created["daily_metrics"] += 1

        session.commit()
        MetricsCalculator.calculate_daily_metrics(session)
        session.commit()

        logger.info("Demo data seeded: %s", created)
        return created

    except Exception as e:
        session.rollback()
        logger.error("Seed failed: %s", e)
        raise
    finally:
        session.close()
