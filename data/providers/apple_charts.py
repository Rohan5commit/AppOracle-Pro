"""
Apple App Store top charts via iTunes RSS JSON feed.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional

import requests

from data.providers.base import ParsedAppEntry, StoreProvider

logger = logging.getLogger(__name__)

DEFAULT_CHART_URL = (
    "https://itunes.apple.com/{country}/rss/topfreeapplications/limit={limit}/json"
)


def _cfg(key: str, default: str = "") -> str:
    try:
        from app.config_manager import get
        return get(key, default)
    except ImportError:
        return os.getenv(key, default) or default


class AppleChartProvider(StoreProvider):
    """Fetches and parses Apple top free applications chart."""

    name = "apple_charts"
    platform = "apple"

    def __init__(
        self,
        country: Optional[str] = None,
        limit: int = 100,
        url: Optional[str] = None,
        timeout: int = 15,
    ):
        self.country = (country or _cfg("ITUNES_RSS_COUNTRY", "us")).lower()
        self.limit = limit
        self.url = url or _cfg("APPLE_RSS_URL", "") or None
        self.timeout = timeout

    def chart_url(self) -> str:
        if self.url and "{country}" not in self.url and "itunes.apple.com" in self.url:
            return self.url
        return DEFAULT_CHART_URL.format(country=self.country, limit=self.limit)

    def fetch_chart(self) -> Dict[str, Any]:
        url = self.chart_url()
        headers = {"User-Agent": "AppOracle-Pro/1.0 (+https://github.com/seanebones-lang/AppOracle-Pro)"}
        try:
            logger.info("Fetching Apple chart: %s", url)
            response = requests.get(url, timeout=self.timeout, headers=headers)
            response.raise_for_status()
            data = response.json()
            return {"raw": data, "status": response.status_code, "error": None, "url": url}
        except requests.RequestException as e:
            logger.error("Apple chart fetch failed: %s", e)
            return {"raw": None, "status": None, "error": str(e), "url": url}
        except ValueError as e:
            logger.error("Apple chart JSON parse failed: %s", e)
            return {"raw": None, "status": None, "error": str(e), "url": url}

    def parse_entries(self, raw: Dict[str, Any]) -> List[ParsedAppEntry]:
        if raw.get("error") or not raw.get("raw"):
            return []

        payload = raw["raw"]
        entries: List[ParsedAppEntry] = []

        try:
            feed = payload.get("feed", {})
            items = feed.get("entry", [])
            if isinstance(items, dict):
                items = [items]

            for rank, item in enumerate(items, start=1):
                name = _text(item.get("im:name", {}))
                artist = _text(item.get("im:artist", {}))
                summary = _text(item.get("summary", {})) or _text(item.get("content", {}))
                category = _label(item.get("category", {}))
                link = item.get("id", {})
                if isinstance(link, dict):
                    app_url = link.get("label", "") or link.get("attributes", {}).get("href", "")
                    store_id = link.get("attributes", {}).get("im:id")
                else:
                    app_url = str(link)
                    store_id = None

                rating_block = item.get("im:rating", {})
                rating = float(_text(rating_block) or 0)

                review_block = item.get("im:ratingCount", {})
                review_count = int(_text(review_block) or 0)

                bundle = item.get("id", {})
                bundle_id = None
                if isinstance(bundle, dict):
                    bundle_id = bundle.get("attributes", {}).get("im:bundleId")

                icon = item.get("im:image", [])
                icon_url = None
                if isinstance(icon, list) and icon:
                    icon_url = _text(icon[-1])
                elif isinstance(icon, dict):
                    icon_url = _text(icon)

                if not name or not app_url:
                    continue

                entries.append(
                    ParsedAppEntry(
                        name=name,
                        app_store_url=app_url,
                        category=category or "Unknown",
                        description=summary,
                        developer=artist,
                        rating=rating,
                        review_count=review_count,
                        current_rank=rank,
                        store_id=str(store_id) if store_id else None,
                        bundle_id=bundle_id,
                        platform="apple",
                        icon_url=icon_url,
                        ingest_source="apple_charts",
                    )
                )

            logger.info("Parsed %s Apple chart entries", len(entries))
        except Exception as e:
            logger.error("Apple chart parse error: %s", e)

        return entries


def _text(node: Any) -> str:
    if node is None:
        return ""
    if isinstance(node, dict):
        return str(node.get("label", "") or "")
    return str(node)


def _label(node: Any) -> str:
    if isinstance(node, dict):
        attrs = node.get("attributes", {})
        return str(attrs.get("label", "") or _text(node))
    return _text(node)
