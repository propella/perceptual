import time
from datetime import date

import pytest
import responses

from scripts.scrapers.bijutsu_techo import BijutsuTechoScraper

SAMPLE_HTML = """
<html>
<body>
<a href="/exhibitions/12345">
    <h3>メディアアート展</h3>
    <img src="https://imgix.net/image.jpg">
    <span>2026.03.01 - 05.31</span>
</a>
<a href="/exhibitions/67890">
    <h3>インスタレーション展</h3>
    <span>2026.04.01 - 06.30</span>
</a>
</body>
</html>
"""

SAMPLE_HTML_WITH_NUXT = """
<html>
<body>
<script>
window.__NUXT__ = {"data":[{"exhibitions":[{"id":123,"title":"テスト展","museumName":"テスト美術館","imageUrl":"https://example.com/img.jpg","periods":[{"startAt":1772470800,"endAt":1780329600}]}]}]}
</script>
</body>
</html>
"""


class TestBijutsuTechoScraper:
    @responses.activate
    def test_scrape_html_fallback(self):
        responses.add(
            responses.GET,
            "https://bijutsutecho.com/exhibitions",
            body=SAMPLE_HTML,
            status=200,
        )

        scraper = BijutsuTechoScraper()
        exhibitions = scraper.scrape()

        assert len(exhibitions) == 2
        assert exhibitions[0].title == "メディアアート展"
        assert exhibitions[0].source == "bijutsu_techo"

    @responses.activate
    def test_scrape_extracts_dates_from_html(self):
        responses.add(
            responses.GET,
            "https://bijutsutecho.com/exhibitions",
            body=SAMPLE_HTML,
            status=200,
        )

        scraper = BijutsuTechoScraper()
        exhibitions = scraper.scrape()

        assert exhibitions[0].start_date.month == 3
        assert exhibitions[0].end_date.month == 5

    @responses.activate
    def test_scrape_extracts_image(self):
        responses.add(
            responses.GET,
            "https://bijutsutecho.com/exhibitions",
            body=SAMPLE_HTML,
            status=200,
        )

        scraper = BijutsuTechoScraper()
        exhibitions = scraper.scrape()

        assert "imgix.net" in exhibitions[0].image_url

    @responses.activate
    def test_scrape_builds_correct_url(self):
        responses.add(
            responses.GET,
            "https://bijutsutecho.com/exhibitions",
            body=SAMPLE_HTML,
            status=200,
        )

        scraper = BijutsuTechoScraper()
        exhibitions = scraper.scrape()

        assert exhibitions[0].source_url == "https://bijutsutecho.com/exhibitions/12345"

    @responses.activate
    def test_scrape_deduplicates_by_url(self):
        """Test that duplicate URLs are filtered out."""
        html_with_duplicates = """
        <html>
        <body>
        <a href="/exhibitions/12345">
            <h3>展覧会A</h3>
            <span>2026.03.01 - 05.31</span>
        </a>
        <a href="/exhibitions/12345">
            <h3>展覧会A</h3>
            <span>2026.03.01 - 05.31</span>
        </a>
        <a href="/exhibitions/67890">
            <h3>展覧会B</h3>
            <span>2026.04.01 - 06.30</span>
        </a>
        </body>
        </html>
        """
        responses.add(
            responses.GET,
            "https://bijutsutecho.com/exhibitions",
            body=html_with_duplicates,
            status=200,
        )

        scraper = BijutsuTechoScraper()
        exhibitions = scraper.scrape()

        assert len(exhibitions) == 2
        urls = [e.source_url for e in exhibitions]
        assert len(urls) == len(set(urls))

    @pytest.mark.parametrize("timezone", ["UTC", "Asia/Tokyo"])
    def test_nuxt_dates_do_not_depend_on_the_time_zone(self, timezone, monkeypatch):
        """GitHub Actions runs in UTC, where midnight in Japan is the day before."""
        item = {
            "id": 19327,
            "title": "マティス　黒と白の詩学",
            "museumName": "国立西洋美術館",
            "periods": [{"startDate": 1805468400, "endDate": 1815922800}],
        }
        with monkeypatch.context() as m:
            m.setenv("TZ", timezone)
            time.tzset()
            exhibition = BijutsuTechoScraper()._parse_nuxt_item(item)
        time.tzset()

        assert exhibition.start_date == date(2027, 3, 20)
        assert exhibition.end_date == date(2027, 7, 19)
