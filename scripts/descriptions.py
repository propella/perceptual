"""Fetch exhibition descriptions from detail pages.

List pages do not contain descriptions, so exhibitions could otherwise be
filtered only by their titles.
"""

import logging
import re
import time
from collections import Counter
from datetime import date

from bs4 import BeautifulSoup

from scripts.scrapers.base import BaseScraper, Exhibition

logger = logging.getLogger(__name__)

# Where each source keeps the description in its detail page.
# Sources that are missing here are not fetched:
# - tokyo_art_beat lists about 1,000 exhibitions, too many to fetch every day
# - nt, maker_faire and hakubutsu_fes always match by their tags
DESCRIPTION_SELECTORS = {
    "bijutsu_techo": ".c_detail-main__body",
    "artscape": 'meta[property="og:description"]',
    "artagenda": "#exAbout p",
    "mot": ".c-mf-richtext p",
    "mori_art_museum": ".content-main article p",
    "design_sight": "article.mainArea .clmBody p",
    "nmao": ".pagebody .overflow p",
    "kanazawa21": ".section__body > .content p",
    "icc": 'meta[property="og:description"]',
}

REQUEST_INTERVAL_SECONDS = 0.5
EXCERPT_LENGTH = 200


class _DetailPageFetcher(BaseScraper):
    """Reuse the HTTP settings of the scrapers."""

    def scrape(self) -> list[Exhibition]:
        return []


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def extract_description(soup: BeautifulSoup, source: str) -> str | None:
    """Extract the full description from a detail page."""
    parts = []
    for element in soup.select(DESCRIPTION_SELECTORS[source]):
        if element.name == "meta":
            # The value may contain markup such as "<br />"
            element = BeautifulSoup(element.get("content", ""), "lxml")
        for link in element.select("a[href$='.pdf']"):
            link.decompose()
        for br in element.select("br"):
            br.replace_with(" ")
        # No separator, since words may be split by inline tags
        text = _normalize(element.get_text())
        # "＞" marks a link to another page
        if not text.startswith("＞"):
            parts.append(text)
    return _normalize(" ".join(parts)) or None


def add_descriptions(
    exhibitions: list[Exhibition],
    existing: list[Exhibition],
    today: date,
    fetcher: BaseScraper | None = None,
    interval: float = REQUEST_INTERVAL_SECONDS,
) -> None:
    """Fill in missing descriptions of ongoing and upcoming exhibitions.

    When a page can't be read, the previously published description and matched
    keywords are kept, so that the exhibition does not vanish for a day.
    """
    fetcher = fetcher or _DetailPageFetcher()
    published = {ex.source_url: ex for ex in existing}
    attempts: Counter[str] = Counter()
    successes: Counter[str] = Counter()

    for ex in exhibitions:
        if (
            ex.description
            or ex.source not in DESCRIPTION_SELECTORS
            or ex.end_date < today
        ):
            continue

        if attempts:
            time.sleep(interval)
        attempts[ex.source] += 1
        try:
            ex.description = extract_description(
                fetcher.fetch(ex.source_url), ex.source
            )
        except Exception as e:
            logger.warning(f"  Failed to fetch description of {ex.source_url}: {e}")

        if ex.description:
            successes[ex.source] += 1
        elif previous := published.get(ex.source_url):
            ex.description = previous.description
            ex.matched_keywords = previous.matched_keywords
            ex.is_excerpt = previous.is_excerpt

    for source, count in attempts.items():
        level = logging.INFO if successes[source] else logging.WARNING
        logger.log(level, f"Descriptions from {source}: {successes[source]}/{count}")


def make_excerpt(text: str, max_length: int = EXCERPT_LENGTH) -> str:
    """Shorten text, preferably at the end of a sentence."""
    if len(text) <= max_length:
        return text
    head = text[:max_length]
    end = head.rfind("。")
    if end >= max_length // 2:
        return head[: end + 1]
    return head[: max_length - 1] + "…"


def shorten_descriptions(exhibitions: list[Exhibition]) -> None:
    """Replace full descriptions with excerpts before publishing."""
    for ex in exhibitions:
        if ex.description:
            ex.description = make_excerpt(ex.description)
