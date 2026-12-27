from datetime import date, datetime

from bs4 import BeautifulSoup

from scripts.scrapers.base import BaseScraper, Exhibition


class MOTScraper(BaseScraper):
    """Scraper for Museum of Contemporary Art Tokyo (東京都現代美術館).

    The exhibitions page is rendered in the browser from a JSON file, so read that directly.
    """

    source_name = "mot"
    base_url = "https://www.mot-art-museum.jp"
    events_url = "https://www.mot-art-museum.jp/json/exhibitions/exhibitions.json"

    def scrape(self) -> list[Exhibition]:
        """Scrape current and upcoming exhibitions from MOT."""
        response = self.session.get(self.events_url, timeout=30)
        response.raise_for_status()
        today = date.today()
        exhibitions = []
        seen_urls = set()

        for item in response.json():
            try:
                exhibition = self._parse_item(item)
            except Exception:
                continue
            # The file also lists every past exhibition
            if not exhibition or exhibition.end_date < today:
                continue
            if exhibition.source_url not in seen_urls:
                exhibitions.append(exhibition)
                seen_urls.add(exhibition.source_url)

        return exhibitions

    def _parse_item(self, item: dict) -> Exhibition | None:
        """Parse a single exhibition entry."""
        title = " ".join(
            text
            for text in (
                self._strip_html(item.get("title")),
                self._strip_html(item.get("subTitle")),
            )
            if text
        )
        permalink = item.get("permalink")
        if not title or not permalink:
            return None

        image = item.get("imagePc")
        return Exhibition(
            title=title,
            venue="東京都現代美術館",
            address="東京都江東区三好4-1-1",
            start_date=datetime.strptime(item["start"], "%Y%m%d").date(),
            end_date=datetime.strptime(item["end"], "%Y%m%d").date(),
            source_url=self._absolute_url(permalink),
            source=self.source_name,
            image_url=self._absolute_url(image) if image else None,
        )

    def _absolute_url(self, path: str) -> str:
        return f"{self.base_url}{path}" if path.startswith("/") else path

    def _strip_html(self, text: str | None) -> str:
        """Titles may contain tags such as <br>."""
        return BeautifulSoup(text or "", "lxml").get_text(" ", strip=True)
