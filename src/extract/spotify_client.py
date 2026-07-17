"""
Spotify Web API
"""
import base64
import time
from datetime import datetime, timezone
from typing import Iterator, Optional

import requests

from src.utils.config import settings
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

TOKEN_URL = "https://accounts.spotify.com/api/token"
SEARCH_URL = "https://api.spotify.com/v1/search"


class SpotifyClient:
    def __init__(self, client_id: str = None, client_secret: str = None):
        self.client_id = client_id or settings.spotify_client_id
        self.client_secret = client_secret or settings.spotify_client_secret
        self._token: Optional[str] = None
        self._token_expires_at: float = 0

    def _get_token(self) -> str:
        if self._token and time.time() < self._token_expires_at:
            return self._token

        auth = base64.b64encode(
            f"{self.client_id}:{self.client_secret}".encode()
        ).decode()
        resp = requests.post(
            TOKEN_URL,
            headers={"Authorization": f"Basic {auth}"},
            data={"grant_type": "client_credentials"},
            timeout=10,
        )
        resp.raise_for_status()
        payload = resp.json()
        self._token = payload["access_token"]
        # refresh
        self._token_expires_at = time.time() + payload["expires_in"] - 30
        return self._token

    def _get(self, url: str, params: dict, max_retries: int = 3) -> dict:
        for attempt in range(max_retries):
            resp = requests.get(
                url,
                headers={"Authorization": f"Bearer {self._get_token()}"},
                params=params,
                timeout=10,
            )
            if resp.status_code == 429:
                retry_after = int(resp.headers.get("Retry-After", 1))
                logger.warning("Spotify rate-limited, sleeping %ss", retry_after)
                time.sleep(retry_after)
                continue
            if resp.status_code >= 400:
                logger.error(
                    "Spotify API error %s for %s params=%s body=%s",
                    resp.status_code, url, params, resp.text[:500],
                )
            resp.raise_for_status()
            return resp.json()
        raise RuntimeError(f"Spotify API failed after {max_retries} retries: {url}")

    def search_track(self, song_title: str, artist: Optional[str] = None, limit: int = 10) -> dict:
        # Spotify max `limit` for /search to 10
        limit = min(limit, 10)
        query = f"track:{song_title}"
        if artist:
            query += f" artist:{artist}"
        return self._get(SEARCH_URL, {"q": query, "type": "track", "limit": limit})

    def extract_recordings(self, song_title: str, song_code: int,
                            artist: Optional[str] = None) -> Iterator[dict]:
        data = self.search_track(song_title, artist)
        for item in data.get("tracks", {}).get("items", []):
            isrc = item.get("external_ids", {}).get("isrc")
            if not isrc:
                logger.info("Skipping track without ISRC: %s", item.get("name"))
                continue
            yield {
                "song_code": song_code,
                "isrc": isrc,
                "recording_title": item["name"],
                "artist_name": ", ".join(a["name"] for a in item["artists"]),
                "album": item["album"]["name"],
                "release_date": item["album"].get("release_date"),
                "spotify_track_id": item["id"],
                "label": item["album"].get("label"),
                "source": "spotify",
                "ingested_at": datetime.now(timezone.utc).isoformat(),
            }
