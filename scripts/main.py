#!/usr/bin/env python3
"""Main script to scrape exhibitions and generate output files."""

import json
import logging
import os
from datetime import date, datetime
from pathlib import Path

from scripts.descriptions import add_descriptions, shorten_descriptions
from scripts.filters import filter_exhibitions
from scripts.generator import generate_ics, generate_json
from scripts.scrapers import (
    ArtagendaScraper,
    ArtscapeScraper,
    BijutsuTechoScraper,
    DesignSightScraper,
    HakubutsuFesScraper,
    ICCScraper,
    Kanazawa21Scraper,
    MakerFaireScraper,
    ManualScraper,
    MoriArtMuseumScraper,
    NMAOScraper,
    NTScraper,
    TokyoArtBeatScraper,
)
from scripts.scrapers.base import JST, Exhibition

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

SCRAPERS = [
    TokyoArtBeatScraper,
    BijutsuTechoScraper,
    ICCScraper,
    DesignSightScraper,
    MoriArtMuseumScraper,
    ArtscapeScraper,
    ArtagendaScraper,
    Kanazawa21Scraper,
    NMAOScraper,
    MakerFaireScraper,
    NTScraper,
    HakubutsuFesScraper,
    ManualScraper,
]

OUTPUT_DIR = Path(__file__).parent.parent / "docs" / "data"


def today_in_japan() -> date:
    """Return today's date in Japan, regardless of the runner's time zone."""
    return datetime.now(JST).date()


def load_existing_exhibitions(json_path: Path) -> list[Exhibition]:
    """Load exhibitions from existing JSON file. Returns empty list if file doesn't exist."""
    if not json_path.exists():
        return []
    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)
    exhibitions = []
    for item in data.get("exhibitions", []):
        # Read from its file every time, so that removed entries do not stay published
        if item.get("source") == ManualScraper.source_name:
            continue
        try:
            exhibitions.append(
                Exhibition(
                    title=item["title"],
                    venue=item["venue"],
                    start_date=date.fromisoformat(item["startDate"]),
                    end_date=date.fromisoformat(item["endDate"]),
                    source_url=item["sourceUrl"],
                    source=item["source"],
                    description=item.get("description"),
                    address=item.get("address"),
                    image_url=item.get("imageUrl"),
                    tags=item.get("tags") or None,
                    matched_keywords=item.get("matchedKeywords") or None,
                    is_excerpt=True,
                )
            )
        except (KeyError, ValueError):
            continue
    return exhibitions


def merge_exhibitions(
    existing: list[Exhibition], new: list[Exhibition], today: date
) -> list[Exhibition]:
    """Merge existing and newly scraped exhibitions.

    - Existing active exhibitions (end_date >= today) are preserved.
    - New exhibitions overwrite existing ones with the same source_url.
    - Expired exhibitions (end_date < today) are dropped, whether existing or new.
    """
    merged = {ex.source_url: ex for ex in [*existing, *new]}
    return [ex for ex in merged.values() if ex.end_date >= today]


def deduplicate_exhibitions(exhibitions: list) -> list:
    """Remove duplicate exhibitions based on source_url."""
    seen_urls: set[str] = set()
    unique = []
    for exhibition in exhibitions:
        if exhibition.source_url not in seen_urls:
            seen_urls.add(exhibition.source_url)
            unique.append(exhibition)
    return unique


def drop_invalid_date_ranges(exhibitions: list) -> list:
    """Remove exhibitions whose end_date is before start_date."""
    valid = []
    for exhibition in exhibitions:
        if exhibition.end_date < exhibition.start_date:
            logger.warning(
                f"  Skipping invalid date range ({exhibition.source}): "
                f"{exhibition.title} {exhibition.start_date} - {exhibition.end_date}"
            )
            continue
        valid.append(exhibition)
    return valid


def warn(message: str) -> None:
    """Log a warning, and show it on the run page when running in GitHub Actions."""
    logger.warning(message)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        # "%" starts an escape sequence in workflow commands
        escaped = message.replace("%", "%25")
        print(f"::warning title=Scraper::{escaped}", flush=True)


def run_scrapers(scraper_classes: list) -> list[Exhibition]:
    """Run each scraper, warning about sources that fail or return nothing."""
    all_exhibitions: list[Exhibition] = []
    for scraper_class in scraper_classes:
        scraper = scraper_class()
        logger.info(f"Scraping {scraper.source_name}...")
        try:
            exhibitions = scraper.scrape()
        except Exception as e:
            # Playwright errors carry a long help text after the first line
            reason = (str(e).splitlines() or [""])[0] or type(e).__name__
            warn(f"{scraper.source_name}: scraping failed: {reason}")
            continue
        logger.info(f"  Found {len(exhibitions)} exhibitions")
        if not exhibitions:
            warn(
                f"{scraper.source_name}: 0 exhibitions found "
                "(the site may have changed, or it has no exhibitions now)"
            )
        all_exhibitions.extend(exhibitions)
    return all_exhibitions


def main():
    """Run all scrapers and generate output files."""
    all_exhibitions = run_scrapers(SCRAPERS)

    # Drop broken data first so that it neither breaks ICS generation nor
    # overwrites a valid existing exhibition with the same URL
    all_exhibitions = drop_invalid_date_ranges(all_exhibitions)

    # Remove duplicates across all sources
    all_exhibitions = deduplicate_exhibitions(all_exhibitions)
    logger.info(f"Total exhibitions (after dedup): {len(all_exhibitions)}")

    # Merge with existing exhibitions to preserve ongoing events
    json_path = OUTPUT_DIR / "exhibitions.json"
    existing = drop_invalid_date_ranges(load_existing_exhibitions(json_path))
    logger.info(f"Loaded {len(existing)} existing exhibitions")
    today = today_in_japan()

    # Descriptions are needed to find exhibitions whose titles have no keywords
    add_descriptions(all_exhibitions, existing, today)

    all_exhibitions = merge_exhibitions(existing, all_exhibitions, today)
    logger.info(f"After merge: {len(all_exhibitions)} exhibitions")

    # Filter by keywords
    filtered = filter_exhibitions(all_exhibitions)
    logger.info(f"After filtering: {len(filtered)} exhibitions")

    # The full text was only needed for filtering
    shorten_descriptions(filtered)

    # Generate output files
    ics_path = OUTPUT_DIR / "exhibitions.ics"

    generate_json(filtered, json_path)
    logger.info(f"Generated {json_path}")

    generate_ics(filtered, ics_path)
    logger.info(f"Generated {ics_path}")


if __name__ == "__main__":
    main()
