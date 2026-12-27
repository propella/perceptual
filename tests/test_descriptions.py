from datetime import date

import pytest
import requests
from bs4 import BeautifulSoup

from scripts.descriptions import (
    EXCERPT_LENGTH,
    add_descriptions,
    extract_description,
    make_excerpt,
    shorten_descriptions,
)
from scripts.scrapers.base import Exhibition

TODAY = date(2026, 12, 27)


def make_exhibition(url="https://example.com/1", source="mot", **kwargs):
    values = {
        "title": "テスト展",
        "venue": "テスト美術館",
        "start_date": date(2026, 12, 1),
        "end_date": date(2027, 1, 31),
        "source_url": url,
        "source": source,
    }
    return Exhibition(**(values | kwargs))


class FakeFetcher:
    """Return prepared pages. URLs without a page fail."""

    def __init__(self, pages=None):
        self.pages = pages or {}
        self.requested = []

    def fetch(self, url):
        self.requested.append(url)
        if url not in self.pages:
            raise requests.ConnectionError("no page")
        return BeautifulSoup(self.pages[url], "lxml")


# Reduced copies of the structure of the real pages
PAGES = {
    "bijutsu_techo": """
        <main><div class="c_detail-main__body"><div>　本文1。<br><br>　本文2。</div></div>
        <p>関連記事</p></main>""",
    "artscape": """
        <meta property="og:description" content="本文1。&lt;br /&gt;&#10;本文2。">
        <p>広告</p>""",
    "artagenda": """
        <meta property="og:description" content="テスト展が開催。">
        <div id="copy"><p>サイトの紹介</p></div>
        <section id="exAbout"><p>本文1。</p><p>本文2。</p></section>
        <section id="reviews"><p>鑑賞レポート</p></section>""",
    "mot": """
        <meta property="og:description" content="館の紹介">
        <div class="c-mf-richtext">
        <p><a href="/list.pdf">出品リスト(PDF)</a>本<span>文</span>1。</p></div>
        <div class="c-mf-richtext"><p>本文2。</p></div>
        <div class="c-mf-img"><p class="c-mf-img__caption">図版</p></div>""",
    "mori_art_museum": """
        <div class="content-main"><article><p>本文1。</p><p>本文2。</p></article></div>
        <footer><p>館の紹介</p></footer>""",
    "design_sight": """
        <article class="mainArea"><section><div class="clmBody btmSpc">
        <p>＞展覧会チラシをダウンロードする（PDF）</p>
        <p>本文1。</p><p>本文2。</p></div></section></article>
        <footer><p>© 21_21 DESIGN SIGHT</p></footer>""",
    "nmao": """
        <article><div class="pagebody"><div class="overflow"><p>本文1。</p><p>本文2。</p></div>
        <div class="exsection"><p class="wp-caption">図版</p><p>音声ガイド</p></div>
        </div></article>""",
    "kanazawa21": """
        <div class="section__body"><div class="information"><p>10:00～18:00</p></div>
        <div class="content"><article><p>本文1。</p><p>本文2。</p></article></div></div>""",
    "icc": '<meta property="og:description" content="本文1。 本文2。"><p>推奨ブラウザ</p>',
}


class TestExtractDescription:
    @pytest.mark.parametrize("source", PAGES)
    def test_extracts_only_the_description(self, source):
        soup = BeautifulSoup(PAGES[source], "lxml")
        assert extract_description(soup, source) == "本文1。 本文2。"

    def test_returns_none_when_missing(self):
        soup = BeautifulSoup("<p>別の内容</p>", "lxml")
        assert extract_description(soup, "mot") is None


class TestAddDescriptions:
    def test_fetches_description(self):
        ex = make_exhibition()
        fetcher = FakeFetcher({ex.source_url: PAGES["mot"]})
        add_descriptions([ex], [], TODAY, fetcher, interval=0)
        assert ex.description == "本文1。 本文2。"
        assert ex.is_excerpt is False

    def test_skips_exhibitions_that_need_no_description(self):
        fetcher = FakeFetcher()
        add_descriptions(
            [
                make_exhibition(description="既にある"),
                make_exhibition(source="tokyo_art_beat"),
                make_exhibition(end_date=date(2026, 12, 26)),
            ],
            [],
            TODAY,
            fetcher,
            interval=0,
        )
        assert fetcher.requested == []

    def test_failure_does_not_stop_others(self):
        failing = make_exhibition("https://example.com/1")
        working = make_exhibition("https://example.com/2")
        fetcher = FakeFetcher({working.source_url: PAGES["mot"]})
        add_descriptions([failing, working], [], TODAY, fetcher, interval=0)
        assert failing.description is None
        assert working.description == "本文1。 本文2。"

    def test_failure_keeps_published_result(self):
        ex = make_exhibition()
        previous = make_exhibition(
            description="抜粋", matched_keywords=["キネティック"], is_excerpt=True
        )
        add_descriptions([ex], [previous], TODAY, FakeFetcher(), interval=0)
        assert ex.description == "抜粋"
        assert ex.matched_keywords == ["キネティック"]
        assert ex.is_excerpt is True


class TestExcerpt:
    def test_short_text_is_unchanged(self):
        assert make_excerpt("短い文。") == "短い文。"

    def test_cuts_at_sentence_end(self):
        assert make_excerpt("あ" * 149 + "。" + "い" * 100) == "あ" * 149 + "。"

    def test_cuts_long_sentence_with_ellipsis(self):
        result = make_excerpt("短い。" + "あ" * 500)
        assert len(result) == EXCERPT_LENGTH
        assert result.endswith("…")

    def test_shorten_descriptions(self):
        exhibitions = [make_exhibition(description="あ" * 500), make_exhibition()]
        shorten_descriptions(exhibitions)
        assert len(exhibitions[0].description) == EXCERPT_LENGTH
        assert exhibitions[1].description is None
