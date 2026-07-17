import json
from typing import List

import psycopg2
import psycopg2.extras

from src.utils.config import settings
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def get_connection():
    return psycopg2.connect(settings.database_url)


def load_songs(conn, songs: List[dict]) -> None:
    if not songs:
        return
    with conn.cursor() as cur:
        psycopg2.extras.execute_values(
            cur,
            """
            INSERT INTO songs (song_code, song_title, original_artist)
            VALUES %s
            ON CONFLICT (song_code) DO UPDATE SET
                song_title = EXCLUDED.song_title,
                original_artist = EXCLUDED.original_artist,
                updated_at = now()
            """,
            [(s["song_code"], s["song_title"], s.get("original_artist")) for s in songs],
        )
    conn.commit()
    logger.info("Upserted %d songs", len(songs))


def load_recordings(conn, recordings: List[dict]) -> None:
    if not recordings:
        return
    with conn.cursor() as cur:
        psycopg2.extras.execute_values(
            cur,
            """
            INSERT INTO recordings
                (isrc, song_code, artist_name, recording_title, album,
                 release_date, label, spotify_track_id, source, ingested_at)
            VALUES %s
            ON CONFLICT (isrc) DO UPDATE SET
                song_code = EXCLUDED.song_code,
                artist_name = EXCLUDED.artist_name,
                recording_title = EXCLUDED.recording_title,
                album = EXCLUDED.album,
                release_date = EXCLUDED.release_date,
                label = EXCLUDED.label,
                ingested_at = EXCLUDED.ingested_at
            """,
            [
                (
                    r["isrc"], r["song_code"], r.get("artist_name"), r["recording_title"],
                    r.get("album"), r.get("release_date"), r.get("label"),
                    r.get("spotify_track_id"), r.get("source", "spotify"), r["ingested_at"],
                )
                for r in recordings
            ],
        )
    conn.commit()
    logger.info("Upserted %d recordings", len(recordings))


def load_videos(conn, videos: List[dict]) -> None:
    if not videos:
        return
    with conn.cursor() as cur:
        psycopg2.extras.execute_values(
            cur,
            """
            INSERT INTO youtube_videos
                (video_id, song_code, channel_id, video_title, artist_name,
                 published_at, ingested_at)
            VALUES %s
            ON CONFLICT (video_id) DO UPDATE SET
                song_code = EXCLUDED.song_code,
                channel_id = EXCLUDED.channel_id,
                video_title = EXCLUDED.video_title,
                artist_name = EXCLUDED.artist_name,
                published_at = EXCLUDED.published_at,
                ingested_at = EXCLUDED.ingested_at
            """,
            [
                (
                    v["video_id"], v["song_code"], v["channel_id"], v["video_title"],
                    v.get("artist_name"), v.get("published_at"), v["ingested_at"],
                )
                for v in videos
            ],
        )
    conn.commit()
    logger.info("Upserted %d videos", len(videos))


def load_quarantine(conn, source: str, rows: List[dict]) -> None:
    if not rows:
        return
    with conn.cursor() as cur:
        psycopg2.extras.execute_values(
            cur,
            """
            INSERT INTO unmatched_records (source, raw_payload, dq_errors)
            VALUES %s
            """,
            [
                (source, json.dumps({k: v for k, v in r.items() if k != "_dq_errors"}),
                 r.get("_dq_errors", []))
                for r in rows
            ],
        )
    conn.commit()
    logger.warning("Quarantined %d rows from %s", len(rows), source)

def log_dq_run(conn, source: str, valid_count: int, quarantined_count: int) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO dq_run_log (source, valid_count, quarantined_count)
            VALUES (%s, %s, %s)
            """,
            (source, valid_count, quarantined_count),
        )
    conn.commit()
    logger.info(
        "Logged dq_run_log: source=%s valid=%d quarantined=%d",
        source, valid_count, quarantined_count,
    )