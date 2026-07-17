from src.transform.matching import match_to_catalog
from src.transform.normalize import normalize_text

CATALOG = [
    {"song_code": 1, "song_title": "Andaikan kau datang kembali", "original_artist": "Noah"},
    {"song_code": 2197, "song_title": "KEMANA", "original_artist": "KOES PLUS"},
    {"song_code": 279, "song_title": "BE FREE", "original_artist": None},
]


def test_normalize_strips_version_qualifiers():
    assert normalize_text("Andaikan kau datang kembali (Acoustic Ver.)") == \
        normalize_text("Andaikan kau datang kembali")


def test_normalize_lowercases_and_strips_punctuation():
    assert normalize_text("BE FREE!!") == "be free"


def test_exact_title_and_artist_matches():
    match = match_to_catalog("Andaikan Kau Datang Kembali", "Noah", CATALOG)
    assert match is not None
    assert match["song"]["song_code"] == 1


def test_matches_despite_version_suffix():
    match = match_to_catalog("Andaikan Kau Datang Kembali (Accoustic Ver.)", "Noah", CATALOG)
    assert match is not None
    assert match["song"]["song_code"] == 1


def test_matches_when_catalog_artist_is_missing():
    match = match_to_catalog("Be Free", "Some Cover Artist", CATALOG)
    assert match is not None
    assert match["song"]["song_code"] == 279


def test_no_match_below_threshold():
    match = match_to_catalog("Completely Unrelated Song Title", "Nobody", CATALOG)
    assert match is None
