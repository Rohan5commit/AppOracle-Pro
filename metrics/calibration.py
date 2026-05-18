"""
Calibration registry for future paid API revenue benchmarks.

When APPFIGURES_API_KEY or similar is configured, weights can override
category revenue tables in metrics.estimates.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class CalibrationRegistry:
    """Loads optional calibration overrides from env or JSON file."""

    def __init__(self, path: Optional[str] = None):
        self.path = path or os.getenv("CALIBRATION_DATA_PATH", "")
        self._overrides: Dict[str, float] = {}
        self._load()

    def _load(self) -> None:
        if self.path and Path(self.path).is_file():
            try:
                with open(self.path, encoding="utf-8") as f:
                    data = json.load(f)
                self._overrides = {
                    k: float(v) for k, v in data.get("revenue_per_download", {}).items()
                }
                logger.info("Loaded %s calibration overrides", len(self._overrides))
            except Exception as e:
                logger.warning("Calibration load failed: %s", e)

        if os.getenv("APPFIGURES_API_KEY"):
            logger.info("APPFIGURES_API_KEY set — paid calibration hook available (stub)")

    def get_revenue_override(self, category: str) -> Optional[float]:
        return self._overrides.get(category)

    @property
    def has_overrides(self) -> bool:
        return bool(self._overrides)
