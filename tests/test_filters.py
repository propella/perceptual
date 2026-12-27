from datetime import date

import pytest

from scripts.filters import (
    DESCRIPTION_LEAD_LENGTH,
    filter_exhibitions,
    find_keywords,
    matches_filter,
)
from scripts.scrapers.base import Exhibition


def make_exhibition(title: str, description: str = "", tags: list[str] | None = None):
    """Helper to create exhibition for testing."""
    return Exhibition(
        title=title,
        venue="テスト美術館",
        start_date=date(2026, 3, 1),
        end_date=date(2026, 5, 31),
        source_url="https://example.com",
        source="test",
        description=description,
        tags=tags,
    )


class TestMatchesFilter:
    def test_matches_genre_keyword(self):
        exhibition = make_exhibition("キネティックアート展")
        assert matches_filter(exhibition) is True

    def test_matches_artist_name(self):
        exhibition = make_exhibition("テオ・ヤンセン展")
        assert matches_filter(exhibition) is True

    @pytest.mark.parametrize(
        "title", ["ブライアン・イーノ展（仮称）", "ブライアン イーノ展", "BRIAN ENO AMBIENT KYOTO"]
    )
    def test_matches_brian_eno(self, title):
        assert find_keywords(make_exhibition(title)) == ["ブライアン・イーノ"]

    def test_matches_english_keyword(self):
        exhibition = make_exhibition("Sound Art Festival")
        assert matches_filter(exhibition) is True

    def test_matches_in_description(self):
        exhibition = make_exhibition("現代美術展", description="メディアアートの最前線")
        assert matches_filter(exhibition) is True

    def test_matches_in_tags(self):
        exhibition = make_exhibition("展覧会", tags=["インスタレーション"])
        assert matches_filter(exhibition) is True

    def test_no_match(self):
        exhibition = make_exhibition("日本画展", description="伝統的な日本画")
        assert matches_filter(exhibition) is False

    def test_case_insensitive(self):
        exhibition = make_exhibition("KINETIC ART")
        assert matches_filter(exhibition) is True

    @pytest.mark.parametrize(
        "title",
        [
            # 人名
            "平良光子「老犬は夢を見る」",
            "生誕100周年記念 安野光雅展",
            "光安義光と村野藤吾―共振するモダンデザイン―",
            "岩合光昭「GORONGOSA」",
            "上白石萌音 写真パネル展",
            "影山凜太郎「合掌」",
            # 無関係な熟語
            "観光ポスター展",
            "出張撮影局",
            "国宝 初音の調度",
            "Filmmaker's Eye",
        ],
    )
    def test_ignores_names_and_unrelated_compounds(self, title):
        assert matches_filter(make_exhibition(title)) is False

    @pytest.mark.parametrize(
        "title",
        [
            "多田美波―光、凛と ゆれる",
            "ウジェーヌ・ブーダン展―瞬間の美学、光の探求",
            "Noctis：影と光のグラスアート",
            "江康泉　電気心音",
            "ジェニファー・リー　土の陰影",
            "虚空の音",
            "明和電機 受注で作った機械たち展",
            "Maker Faire Tokyo 2026",
        ],
    )
    def test_keeps_relevant_short_keywords(self, title):
        assert matches_filter(make_exhibition(title)) is True

    def test_artist_name_in_description(self):
        exhibition = make_exhibition(
            "コレクション2", description="出品作家：荒川修作、ジャン・ティンゲリー、斉藤陽子"
        )
        assert find_keywords(exhibition) == ["ジャン・ティンゲリー"]

    def test_few_broad_keywords_in_description_do_not_match(self):
        exhibition = make_exhibition(
            "陶芸展", description="広い空間に陶芸作品によるインスタレーションを展開する。"
        )
        assert matches_filter(exhibition) is False

    def test_several_broad_keywords_in_description_match(self):
        exhibition = make_exhibition(
            "回顧展",
            description="音楽、光、映像、空間、生成的システムを貫く創造原理として捉える。",
        )
        assert find_keywords(exhibition) == ["音", "光", "空間"]

    def test_end_of_long_description_matches_only_artists(self):
        filler = "あ" * DESCRIPTION_LEAD_LENGTH
        career = make_exhibition("展覧会", filler + "メディアアートを修了")
        artist = make_exhibition("展覧会", filler + "鈴木昭男")
        assert matches_filter(career) is False
        assert matches_filter(artist) is True

    def test_music_tag_does_not_match(self):
        assert matches_filter(make_exhibition("展覧会", tags=["音楽"])) is False


class TestFilterExhibitions:
    def test_filters_list(self):
        exhibitions = [
            make_exhibition("キネティックアート展"),
            make_exhibition("日本画展"),
            make_exhibition("サウンドアート展"),
        ]
        result = filter_exhibitions(exhibitions)
        assert len(result) == 2
        assert result[0].title == "キネティックアート展"
        assert result[1].title == "サウンドアート展"

    def test_empty_list(self):
        assert filter_exhibitions([]) == []

    def test_no_matches(self):
        exhibitions = [
            make_exhibition("日本画展"),
            make_exhibition("油絵展"),
        ]
        assert filter_exhibitions(exhibitions) == []

    def test_records_matched_keywords(self):
        result = filter_exhibitions([make_exhibition("光と影のモビール")])
        assert result[0].matched_keywords == ["光", "影"]

    def test_published_item_keeps_recorded_match(self):
        """The excerpt may not include the part of the text that matched."""
        exhibition = make_exhibition("コレクション2", description="抜粋")
        exhibition.is_excerpt = True
        exhibition.matched_keywords = ["ジャン・ティンゲリー"]
        assert filter_exhibitions([exhibition]) == [exhibition]

    def test_published_item_without_recorded_match_is_checked_again(self):
        exhibition = make_exhibition("安野光雅展")
        exhibition.is_excerpt = True
        assert filter_exhibitions([exhibition]) == []
