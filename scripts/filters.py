import re

from scripts.scrapers.base import Exhibition

_KANJI = "一-龥々"


def _standalone(char: str, *compounds: str) -> str:
    """Pattern for a single kanji that ignores names and unrelated compounds.

    "光" should match "光と影" and "蛍光", but not "平良光子" or "観光".
    """
    alone = f"(?<![{_KANJI}]){char}(?![{_KANJI}])"
    return "|".join([alone, *compounds])


def _compile(patterns: dict[str, str]) -> dict[str, re.Pattern]:
    return {k: re.compile(p, re.IGNORECASE) for k, p in patterns.items()}


# Each entry is "label: regular expression". The label is what gets published.

# Artists always match, even in a long list of participants
ARTIST_KEYWORDS = _compile(
    {
        "テオ・ヤンセン": r"テオ[・\s]?ヤンセン|Theo Jansen",
        "ジャン・ティンゲリー": r"ティンゲリー|Tinguely",
        "藤本由紀夫": r"藤本由紀夫",
        "野村仁": r"野村仁",
        "鈴木昭男": r"鈴木昭男",
        "カワクボリョウタ": r"カワクボリョウタ",
        "ブライアン・イーノ": r"ブライアン[・\s]?イーノ|Brian Eno",
        "rhizomatiks": r"rhizomatiks|ライゾマティクス",
    }
)

# Specific enough for a single mention in a description to match
GENRE_KEYWORDS = _compile(
    {
        "キネティック": r"キネティック|kinetic",
        "サウンドアート": r"サウンド[・\s]?アート|sound art",
        "サウンドインスタレーション": r"サウンド[・\s]?インスタレーション|sound installation",
        "メディアアート": r"メディア[・\s]?アート|media art",
        "インタラクティブ": r"インタラクティブ|interactive",
        "Maker Faire": r"Maker Faire|メイカーフェア",
    }
)

# Meaningful in a title or tag, but too common in the text of a description
TITLE_KEYWORDS = _compile(
    {
        "メイカー": r"メイカー|(?<![a-z])makers?(?![a-z])",
        "ものづくり": r"ものづくり",
    }
)

# Meaningful in a title. A description must mention several of them to match
BROAD_KEYWORDS = _compile(
    {
        "インスタレーション": r"インスタレーション|installation",
        "テクノロジー": r"テクノロジー|technology",
        "機械": r"機械",
        "動く": r"動く",
        "音": _standalone(
            "音", "音楽", "音響", "音色", "音声", "音波", "録音", "無音", "騒音",
            "雑音", "心音", "足音", "跫音", "サウンド",
        ),
        "光": _standalone(
            "光", "光学", "光線", "光彩", "光源", "光跡", "蛍光", "発光", "月光",
            "陽光", "残光", "閃光", "微光", "極光",
        ),
        "影": _standalone("影", "影絵", "陰影", "投影", "幻影"),
        "空間": r"空間",
    }
)

# The number of different BROAD_KEYWORDS that a description needs to match
MIN_BROAD_KEYWORDS_IN_DESCRIPTION = 3

# Genre and broad keywords are searched only in the beginning of a description.
# The rest of a long page is about side events and careers of the artists
DESCRIPTION_LEAD_LENGTH = 1200

# Genre-like broad keywords. A tag such as "音楽" does not mean sound art
_TAG_KEYWORDS = (
    ARTIST_KEYWORDS
    | GENRE_KEYWORDS
    | TITLE_KEYWORDS
    | {k: BROAD_KEYWORDS[k] for k in ("インスタレーション", "テクノロジー")}
)
_ALL_KEYWORDS = ARTIST_KEYWORDS | GENRE_KEYWORDS | TITLE_KEYWORDS | BROAD_KEYWORDS


def _search(patterns: dict[str, re.Pattern], text: str) -> list[str]:
    return [label for label, pattern in patterns.items() if pattern.search(text)]


def find_keywords(exhibition: Exhibition) -> list[str]:
    """Return the labels of the keywords that make an exhibition relevant."""
    found = _search(_ALL_KEYWORDS, exhibition.title)
    found += _search(_TAG_KEYWORDS, " ".join(exhibition.tags or []))

    description = exhibition.description or ""
    lead = description[:DESCRIPTION_LEAD_LENGTH]
    found += _search(ARTIST_KEYWORDS, description)
    found += _search(GENRE_KEYWORDS, lead)
    broad = _search(BROAD_KEYWORDS, lead)
    if len(broad) >= MIN_BROAD_KEYWORDS_IN_DESCRIPTION:
        found += broad

    return list(dict.fromkeys(found))


def matches_filter(exhibition: Exhibition) -> bool:
    """Check if exhibition is relevant."""
    return bool(find_keywords(exhibition))


def filter_exhibitions(exhibitions: list[Exhibition]) -> list[Exhibition]:
    """Keep relevant exhibitions and record the keywords they matched.

    An exhibition loaded from the published data only has an excerpt of its
    description, so its recorded keywords stand in for the missing text.
    """
    result = []
    for exhibition in exhibitions:
        keywords = find_keywords(exhibition)
        if not keywords and exhibition.is_excerpt:
            keywords = [
                k for k in exhibition.matched_keywords or [] if k in _ALL_KEYWORDS
            ]
        if keywords:
            exhibition.matched_keywords = keywords
            result.append(exhibition)
    return result
