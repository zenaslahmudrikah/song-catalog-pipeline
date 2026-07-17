"""
YouTube Data API v3
"""
import time
from typing import Iterator, Optional

import requests

from src.utils.config import settings
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"


class YouTubeClient:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.youtube_api_key

    def search_videos(self, song_title: str, artist: Optional[str] = None,
                       max_results: int = 25, max_retries: int = 3) -> list:
        query = f"{artist} {song_title}" if artist else song_title
        params = {
            "part": "snippet",
            "q": query,
            "type": "video",
            "maxResults": max_results,
            "key": self.api_key,
        }
        for attempt in range(max_retries):
            resp = requests.get(SEARCH_URL, params=params, timeout=10)

            if resp.status_code == 200:
                return resp.json().get("items", [])

            reason = ""
            try:
                reason = resp.json().get("error", {}).get("errors", [{}])[0].get("reason", "")
            except Exception:
                pass

            if resp.status_code == 403 and reason in ("quotaExceeded", "dailyLimitExceeded"):
                logger.error("YouTube daily quota exhausted, skipping remaining videos for %r", query)
                return []

            if resp.status_code == 429 or reason == "rateLimitExceeded":
                wait = 2 ** attempt
                logger.warning("YouTube rate-limited (attempt %d/%d), sleeping %ss: %s",
                               attempt + 1, max_retries, wait, resp.text[:300])
                time.sleep(wait)
                continue

            logger.error("YouTube API error %s for %r: %s", resp.status_code, query, resp.text[:300])
            return []

        logger.error("YouTube API still rate-limited after %d retries, skipping %r", max_retries, query)
        return []

    def extract_videos(self, song_title: str, song_code: int,
                        artist: Optional[str] = None) -> Iterator[dict]:
        from datetime import datetime, timezone

        for item in self.search_videos(song_title, artist):
            snippet = item["snippet"]
            yield {
                "song_code": song_code,
                "video_id": item["id"]["videoId"],
                "channel_id": snippet["channelId"],
                "video_title": snippet["title"],
                "artist_name": artist,
                "published_at": snippet["publishedAt"],
                "source": "youtube",
                "ingested_at": datetime.now(timezone.utc).isoformat(),
            }