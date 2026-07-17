"""
Matching Spotify and YouTube result
"""
from typing import List, Optional, TypedDict

from rapidfuzz import fuzz

from src.transform.normalize import normalize_text
from src.utils.config import settings
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class CatalogSong(TypedDict):
    song_code: int
    song_title: str
    original_artist: Optional[str]


def match_to_catalog(
    candidate_title: str,
    candidate_artist: Optional[str],
    catalog: List[CatalogSong],
    threshold: int = None,
) -> Optional[dict]:
    threshold = threshold if threshold is not None else settings.fuzzy_match_threshold
    norm_title = normalize_text(candidate_title)
    norm_artist = normalize_text(candidate_artist or "")

    best_song, best_score = None, 0.0
    for song in catalog:
        title_score = fuzz.token_sort_ratio(norm_title, normalize_text(song["song_title"]))

        if candidate_artist and song.get("original_artist"):
            artist_score = fuzz.token_sort_ratio(norm_artist, normalize_text(song["original_artist"]))
        else:
            artist_score = 70.0

        score = title_score * 0.7 + artist_score * 0.3
        if score > best_score:
            best_score, best_song = score, song

    if best_song is not None and best_score >= threshold:
        return {"song": best_song, "score": round(best_score, 2)}
    return None
