from scripts.scrapers.base import BaseScraper, Exhibition, parse_japanese_date_range


class NMAOScraper(BaseScraper):
    """Scraper for 国立国際美術館 / National Museum of Art, Osaka (https://www.nmao.go.jp)."""

    source_name = "nmao"
    base_url = "https://www.nmao.go.jp"
    events_url = "https://www.nmao.go.jp/exhibition/current_exhibition/"
    venue = "国立国際美術館"
    address = "大阪府大阪市北区中之島4-2-55"

    def scrape(self) -> list[Exhibition]:
        """Scrape exhibitions from 国立国際美術館."""
        soup = self.fetch(self.events_url)
        exhibitions = []
        seen_urls: set[str] = set()

        for a in soup.select("a[href*='/events/event/']"):
            try:
                exhibition = self._parse_item(a)
                if exhibition and exhibition.source_url not in seen_urls:
                    exhibitions.append(exhibition)
                    seen_urls.add(exhibition.source_url)
            except Exception:
                continue

        return exhibitions

    def _parse_item(self, a) -> Exhibition | None:
        """Parse a single exhibition item from its link element."""
        href = a.get("href", "")
        if not href:
            return None

        source_url = href if href.startswith("http") else f"{self.base_url}{href}"

        # Each exhibition is a card holding separate links for the image and the title
        card = a.find_parent(class_="ex_poster")
        if card is None:
            return None

        heading = card.select_one("h2, h3, h4")
        title = heading.get_text(" ", strip=True) if heading else ""
        if not title:
            return None

        start_date, end_date = parse_japanese_date_range(
            card.get_text(" ", strip=True)
        )
        if not start_date or not end_date:
            return None

        img = card.select_one("img")
        image_url = None
        if img:
            src = img.get("src") or img.get("data-src", "")
            if src.startswith("http"):
                image_url = src
            elif src.startswith("/"):
                image_url = f"{self.base_url}{src}"

        return Exhibition(
            title=title,
            venue=self.venue,
            address=self.address,
            start_date=start_date,
            end_date=end_date,
            source_url=source_url,
            source=self.source_name,
            image_url=image_url,
        )
