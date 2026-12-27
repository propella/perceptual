from datetime import date, timedelta

import responses

from scripts.scrapers.mot import MOTScraper

TODAY = date.today()


def make_item(slug: str, start: date, end: date, **overrides) -> dict:
    return {
        "start": start.strftime("%Y%m%d"),
        "end": end.strftime("%Y%m%d"),
        "title": "現代美術の新展開",
        "subTitle": "",
        "permalink": f"/exhibitions/{slug}/",
        "imagePc": f"/exhibitions/images/{slug}.jpg",
        "type": "exhibitions",
        **overrides,
    }


def scrape(items: list[dict]):
    with responses.RequestsMock() as mock:
        mock.add(responses.GET, MOTScraper.events_url, json=items)
        return MOTScraper().scrape()


class TestMOTScraper:
    def test_scrape_parses_exhibition(self):
        start, end = TODAY - timedelta(days=10), TODAY + timedelta(days=10)
        [exhibition] = scrape([make_item("open", start, end)])

        assert exhibition.title == "現代美術の新展開"
        assert exhibition.source == "mot"
        assert exhibition.venue == "東京都現代美術館"
        assert (exhibition.start_date, exhibition.end_date) == (start, end)
        assert exhibition.source_url == "https://www.mot-art-museum.jp/exhibitions/open/"
        assert exhibition.image_url == (
            "https://www.mot-art-museum.jp/exhibitions/images/open.jpg"
        )

    def test_scrape_keeps_current_and_upcoming_only(self):
        day = timedelta(days=1)
        exhibitions = scrape(
            [
                make_item("past", TODAY - 30 * day, TODAY - day),
                make_item("last-day", TODAY - 30 * day, TODAY),
                make_item("upcoming", TODAY + day, TODAY + 30 * day),
            ]
        )
        assert [e.source_url.split("/")[-2] for e in exhibitions] == ["last-day", "upcoming"]

    def test_scrape_strips_html_from_title(self):
        [exhibition] = scrape(
            [make_item("open", TODAY, TODAY, title="アニュアル<br>島", subTitle="特集 &amp; 展示")]
        )
        assert exhibition.title == "アニュアル 島 特集 & 展示"

    def test_scrape_skips_broken_items(self):
        exhibitions = scrape(
            [
                {**make_item("broken", TODAY, TODAY), "start": ""},
                make_item("ok", TODAY, TODAY),
            ]
        )
        assert len(exhibitions) == 1
