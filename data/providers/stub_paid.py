"""
Stub for paid revenue intelligence APIs (Appfigures, Sensor Tower, App Store Connect).
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List

from data.providers.base import ParsedAppEntry, StoreProvider

logger = logging.getLogger(__name__)


class PaidAPIProvider(StoreProvider):
    """No-op provider until API keys are configured."""

    name = "paid_api"
    platform = "multi"

    def __init__(self):
        self._configured = bool(
            os.getenv("APPFIGURES_API_KEY")
            or os.getenv("SENSOR_TOWER_API_KEY")
            or os.getenv("APPLE_CONNECT_ISSUER_ID")
        )

    def is_configured(self) -> bool:
        return self._configured

    def fetch_chart(self) -> Dict[str, Any]:
        if not self._configured:
            return {
                "raw": None,
                "status": None,
                "error": "Paid API provider not configured. Set APPFIGURES_API_KEY or related env vars.",
                "url": None,
            }
        logger.warning("PaidAPIProvider.fetch_chart is a stub — implement vendor client here")
        return {"raw": [], "status": 200, "error": None, "url": "paid://stub"}

    def parse_entries(self, raw: Dict[str, Any]) -> List[ParsedAppEntry]:
        return []
