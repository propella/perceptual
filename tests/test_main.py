import json
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from scripts import main as main_module
from scripts.generator import generate_json
from scripts.main import (
    deduplicate_exhibitions,
    drop_invalid_date_ranges,
    load_existing_exhibitions,
    merge_exhibitions,
    run_scrapers,
)
from scripts.scrapers.base import Exhibition

TODAY = date(2026, 3, 7)


def make_exhibition(source_url: str, title: str = "Test", end_date: date = date(2026, 5, 31)):
    """Helper to create exhibition for testing."""
    return Exhibition(
        title=title,
        venue="テスト美術館",
        start_date=date(2026, 3, 1),
        end_date=end_date,
        source_url=source_url,
        source="test",
    )


class TestMergeExhibitions:
    def test_new_exhibitions_are_added(self):
        existing = []
        new = [make_exhibition("https://example.com/1", "新展覧会")]
        result = merge_exhibitions(existing, new, TODAY)
        assert len(result) == 1
        assert result[0].title == "新展覧会"

    def test_existing_active_exhibitions_are_preserved(self):
        existing = [make_exhibition("https://example.com/1", "既存展覧会")]
        new = [make_exhibition("https://example.com/2", "新展覧会")]
        result = merge_exhibitions(existing, new, TODAY)
        urls = {ex.source_url for ex in result}
        assert "https://example.com/1" in urls
        assert "https://example.com/2" in urls

    def test_expired_existing_exhibitions_are_dropped(self):
        expired = make_exhibition("https://example.com/old", end_date=date(2026, 3, 6))
        active = make_exhibition("https://example.com/active")
        result = merge_exhibitions([expired, active], [], TODAY)
        urls = {ex.source_url for ex in result}
        assert "https://example.com/old" not in urls
        assert "https://example.com/active" in urls

    def test_expired_new_exhibitions_are_dropped(self):
        expired = make_exhibition("https://example.com/old", end_date=date(2026, 3, 6))
        last_day = make_exhibition("https://example.com/last-day", end_date=TODAY)
        result = merge_exhibitions([], [expired, last_day], TODAY)
        assert [ex.source_url for ex in result] == ["https://example.com/last-day"]

    def test_new_scrape_can_end_existing_exhibition(self):
        existing = [make_exhibition("https://example.com/1")]
        new = [make_exhibition("https://example.com/1", end_date=date(2026, 3, 6))]
        assert merge_exhibitions(existing, new, TODAY) == []

    def test_new_overwrites_existing_same_url(self):
        existing = [make_exhibition("https://example.com/1", "旧タイトル")]
        new = [make_exhibition("https://example.com/1", "新タイトル")]
        result = merge_exhibitions(existing, new, TODAY)
        assert len(result) == 1
        assert result[0].title == "新タイトル"

    def test_existing_not_in_new_scrape_is_preserved(self):
        existing = [make_exhibition("https://example.com/1", "既存のみ")]
        new = [make_exhibition("https://example.com/2", "新規のみ")]
        result = merge_exhibitions(existing, new, TODAY)
        assert len(result) == 2


class TestLoadExistingExhibitions:
    def test_returns_empty_list_if_file_not_exists(self):
        result = load_existing_exhibitions(Path("/nonexistent/path.json"))
        assert result == []

    def test_skips_manual_entries_so_that_removed_ones_disappear(self, tmp_path):
        manual = make_exhibition("https://example.com/manual")
        manual.source = "manual"
        scraped = make_exhibition("https://example.com/scraped")
        path = tmp_path / "exhibitions.json"
        generate_json([manual, scraped], path)
        result = load_existing_exhibitions(path)
        assert [ex.source_url for ex in result] == ["https://example.com/scraped"]

    def test_loads_exhibitions_from_json(self):
        data = {
            "lastUpdated": "2026-03-01T00:00:00+00:00",
            "exhibitions": [
                {
                    "id": "abc123",
                    "title": "テスト展",
                    "venue": "テスト美術館",
                    "startDate": "2026-03-01",
                    "endDate": "2026-05-31",
                    "sourceUrl": "https://example.com/1",
                    "source": "test",
                    "description": None,
                    "address": None,
                    "imageUrl": None,
                    "tags": [],
                }
            ],
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(data, f)
            tmp_path = Path(f.name)
        result = load_existing_exhibitions(tmp_path)
        tmp_path.unlink()
        assert len(result) == 1
        assert result[0].title == "テスト展"
        assert result[0].start_date == date(2026, 3, 1)
        assert result[0].end_date == date(2026, 5, 31)

    def test_skips_invalid_items(self):
        data = {
            "exhibitions": [
                {"id": "bad"},  # missing required fields
                {
                    "id": "ok",
                    "title": "正常展",
                    "venue": "館",
                    "startDate": "2026-03-01",
                    "endDate": "2026-05-31",
                    "sourceUrl": "https://example.com/ok",
                    "source": "test",
                },
            ]
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(data, f)
            tmp_path = Path(f.name)
        result = load_existing_exhibitions(tmp_path)
        tmp_path.unlink()
        assert len(result) == 1
        assert result[0].title == "正常展"


class TestDeduplicateExhibitions:
    def test_removes_duplicates(self):
        exhibitions = [
            make_exhibition("https://example.com/1", "展覧会A"),
            make_exhibition("https://example.com/1", "展覧会A"),
            make_exhibition("https://example.com/2", "展覧会B"),
        ]
        result = deduplicate_exhibitions(exhibitions)
        assert len(result) == 2

    def test_keeps_first_occurrence(self):
        exhibitions = [
            make_exhibition("https://example.com/1", "First"),
            make_exhibition("https://example.com/1", "Second"),
        ]
        result = deduplicate_exhibitions(exhibitions)
        assert result[0].title == "First"

    def test_empty_list(self):
        assert deduplicate_exhibitions([]) == []

    def test_no_duplicates(self):
        exhibitions = [
            make_exhibition("https://example.com/1"),
            make_exhibition("https://example.com/2"),
        ]
        result = deduplicate_exhibitions(exhibitions)
        assert len(result) == 2


class TestDropInvalidDateRanges:
    def test_drops_end_before_start(self):
        exhibitions = [
            make_exhibition("https://example.com/1", "正常", end_date=date(2026, 5, 31)),
            make_exhibition("https://example.com/2", "逆転", end_date=date(2026, 2, 1)),
        ]
        result = drop_invalid_date_ranges(exhibitions)
        assert [e.title for e in result] == ["正常"]

    def test_keeps_single_day(self):
        exhibitions = [make_exhibition("https://example.com/1", end_date=date(2026, 3, 1))]
        assert len(drop_invalid_date_ranges(exhibitions)) == 1


class OkScraper:
    source_name = "ok"

    def scrape(self):
        return [make_exhibition("https://example.com/ok")]


class EmptyScraper:
    source_name = "empty"

    def scrape(self):
        return []


class FailingScraper:
    source_name = "failing"

    def scrape(self):
        raise RuntimeError("100% broken\nsecond line")


class TestRunScrapers:
    def test_warns_only_about_empty_and_failing_sources(self, caplog, monkeypatch):
        monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
        result = run_scrapers([EmptyScraper, FailingScraper, OkScraper])

        assert [ex.source_url for ex in result] == ["https://example.com/ok"]
        warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
        assert len(warnings) == 2
        assert warnings[0].startswith("empty: 0 exhibitions")
        assert warnings[1].startswith("failing: scraping failed")

    def test_emits_annotations_in_github_actions(self, capsys, monkeypatch):
        monkeypatch.setenv("GITHUB_ACTIONS", "true")
        run_scrapers([EmptyScraper, FailingScraper, OkScraper])

        lines = capsys.readouterr().out.splitlines()
        assert len(lines) == 2
        assert lines[0].startswith("::warning title=Scraper::empty: 0 exhibitions")
        assert lines[1].endswith("100%25 broken")

    def test_no_annotations_outside_github_actions(self, capsys, monkeypatch):
        monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
        run_scrapers([EmptyScraper])
        assert "::warning" not in capsys.readouterr().out


class TestMain:
    """main() 全体で、前回の公開データの引き継ぎと終了分の除外を確認する。"""

    @pytest.fixture
    def run_main(self, tmp_path, monkeypatch):
        def run(published, scraped):
            class FakeScraper:
                source_name = "fake"

                def scrape(self):
                    if isinstance(scraped, Exception):
                        raise scraped
                    return scraped

            generate_json(published, tmp_path / "exhibitions.json")
            monkeypatch.setattr(main_module, "OUTPUT_DIR", tmp_path)
            monkeypatch.setattr(main_module, "SCRAPERS", [FakeScraper])
            monkeypatch.setattr(main_module, "today_in_japan", lambda: TODAY)
            main_module.main()
            data = json.loads((tmp_path / "exhibitions.json").read_text())
            ics = (tmp_path / "exhibitions.ics").read_text()
            assert ics.count("BEGIN:VEVENT") == len(data["exhibitions"])
            return [e["title"] for e in data["exhibitions"]]

        return run

    def test_keeps_ongoing_and_drops_ended(self, run_main):
        titles = run_main(
            published=[
                make_exhibition("https://example.com/1", "光 会期中"),
                make_exhibition("https://example.com/2", "光 終了", date(2026, 3, 6)),
            ],
            scraped=[
                make_exhibition("https://example.com/3", "音 新規"),
                make_exhibition("https://example.com/4", "音 終了", date(2026, 3, 6)),
            ],
        )
        assert titles == ["光 会期中", "音 新規"]

    def test_keeps_ongoing_when_scraping_fails(self, run_main):
        published = [make_exhibition("https://example.com/1", "光 会期中")]
        assert run_main(published, RuntimeError("down")) == ["光 会期中"]

    def test_invalid_new_data_does_not_remove_ongoing(self, run_main):
        titles = run_main(
            published=[make_exhibition("https://example.com/1", "光 会期中")],
            scraped=[make_exhibition("https://example.com/1", "光 逆転", date(2026, 2, 1))],
        )
        assert titles == ["光 会期中"]


def test_today_in_japan_is_ahead_of_utc(monkeypatch):
    class FakeDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 3, 6, 15, 30, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(main_module, "datetime", FakeDatetime)
    assert main_module.today_in_japan() == date(2026, 3, 7)
