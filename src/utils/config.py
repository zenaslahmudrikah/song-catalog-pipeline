"""Central place to read configuration from environment variables.

Kept deliberately dependency-light (just python-dotenv) so it works the same
way locally and inside Airflow / any container runtime.
"""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    spotify_client_id: str
    spotify_client_secret: str
    youtube_api_key: str
    database_url: str
    fuzzy_match_threshold: int

    @classmethod
    def load(cls) -> "Settings":
        return cls(
            spotify_client_id=os.environ.get("SPOTIFY_CLIENT_ID", ""),
            spotify_client_secret=os.environ.get("SPOTIFY_CLIENT_SECRET", ""),
            youtube_api_key=os.environ.get("YOUTUBE_API_KEY", ""),
            database_url=os.environ.get(
                "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/song_catalog"
            ),
            fuzzy_match_threshold=int(os.environ.get("FUZZY_MATCH_THRESHOLD", "85")),
        )


settings = Settings.load()
