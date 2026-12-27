import json

from scripts.filters import matches_filter
from scripts.scrapers.manual import ManualScraper


class TestManualScraper:
    def test_reads_exhibitions(self, tmp_path):
        path = tmp_path / "manual.json"
        item = {
            "title": "テスト展",
            "venue": "テスト美術館",
            "startDate": "2027-11-03",
            "endDate": "2028-03-05",
            "sourceUrl": "https://example.com/1",
        }
        path.write_text(json.dumps([item]), encoding="utf-8")
        scraper = ManualScraper()
        scraper.path = path

        [exhibition] = scraper.scrape()

        assert exhibition.title == "テスト展"
        assert exhibition.start_date.isoformat() == "2027-11-03"
        assert exhibition.end_date.isoformat() == "2028-03-05"
        assert exhibition.source == "manual"

    def test_registered_exhibitions_are_valid_and_published(self):
        """Catch mistakes in the real file, which is edited by hand."""
        exhibitions = ManualScraper().scrape()
        urls = [e.source_url for e in exhibitions]
        assert len(urls) == len(set(urls))
        for exhibition in exhibitions:
            assert exhibition.source_url.startswith("https://")
            assert exhibition.start_date <= exhibition.end_date
            assert matches_filter(exhibition), f"No keyword matches {exhibition.title}"
