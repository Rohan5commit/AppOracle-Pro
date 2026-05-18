"""
Ingest health and database status helpers (kept separate to avoid import cycles).
"""

from __future__ import annotations

from typing import Dict, Optional

from sqlalchemy.orm import Session


def get_ingest_health(session: Optional[Session] = None) -> Dict:
    """Return ingest health summary for Settings / lineage UI."""
    from data.pipeline import DatabaseConfig
    from models import App, RSSFeed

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
    except Exception as e:
        return {
            "total_apps": 0,
            "apps_with_reviews_pct": 0.0,
            "feeds": [],
            "last_ingest": None,
            "error": str(e),
        }
    finally:
        if should_close:
            session.close()
