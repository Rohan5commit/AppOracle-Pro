"""Store provider protocol for app chart ingestion."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol


@dataclass
class ParsedAppEntry:
    """Normalized app record from any store provider."""

    name: str
    app_store_url: str
    category: str = "Unknown"
    description: str = ""
    developer: str = ""
    rating: float = 0.0
    review_count: int = 0
    current_rank: Optional[int] = None
    store_id: Optional[str] = None
    bundle_id: Optional[str] = None
    platform: str = "apple"
    icon_url: Optional[str] = None
    ingest_source: str = "unknown"
    extra: Dict[str, Any] = field(default_factory=dict)


class StoreProvider(Protocol):
    """Protocol for chart / store data providers."""

    name: str
    platform: str

    def fetch_chart(self) -> Dict[str, Any]:
        """Fetch raw chart payload. Returns dict with entries, error, status."""

    def parse_entries(self, raw: Dict[str, Any]) -> List[ParsedAppEntry]:
        """Parse raw payload into normalized entries."""
