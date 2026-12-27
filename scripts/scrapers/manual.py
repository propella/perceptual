import json
from datetime import date
from pathlib import Path

from scripts.scrapers.base import BaseScraper, Exhibition


class ManualScraper(BaseScraper):
    """Exhibitions registered by hand, such as those announced long in advance."""

    source_name = "manual"
    path = Path(__file__).parent.parent / "manual_exhibitions.json"

    def scrape(self) -> list[Exhibition]:
        """Read exhibitions from the JSON file."""
        items = json.loads(self.path.read_text(encoding="utf-8"))
        return [
            Exhibition(
                title=item["title"],
                venue=item["venue"],
                address=item.get("address"),
                start_date=date.fromisoformat(item["startDate"]),
                end_date=date.fromisoformat(item["endDate"]),
                source_url=item["sourceUrl"],
                source=self.source_name,
            )
            for item in items
        ]
