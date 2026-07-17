"""
Pipeline entrypoint: extract -> transform (match + dedup) -> quality gate -> load.
"""
import argparse
import csv
from typing import List
import time

from src.extract.spotify_client import SpotifyClient
from src.extract.youtube_client import YouTubeClient
from src.load.loader import (
    get_connection, load_quarantine, load_recordings, load_songs, load_videos, log_dq_run,
)
from src.quality.validators import run_quality_gate, validate_recording, validate_video
from src.transform.dedup import dedupe_recordings, dedupe_videos
from src.transform.matching import match_to_catalog
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def load_catalog(csv_path: str) -> List[dict]:
    catalog = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            catalog.append({
                "song_code": int(row["CODE"]),
                "song_title": row["SONG TITLE"].strip(),
                "original_artist": (row.get("ORIGINAL ARTIST") or "").strip() or None,
            })
    return catalog


def run_pipeline(catalog_path: str, limit: int = None) -> None:
    catalog = load_catalog(catalog_path)
    logger.info("Loaded %d songs from internal catalog", len(catalog))

    if limit:
        catalog_to_process = catalog[:limit]
        logger.info("--limit %d set: only processing the first %d songs", limit, len(catalog_to_process))
    else:
        catalog_to_process = catalog

    spotify = SpotifyClient()
    youtube = YouTubeClient()

    all_recordings, all_videos = [], []
    unmatched: List[dict] = []

    for song in catalog_to_process:
        for rec in spotify.extract_recordings(song["song_title"], song["song_code"],
                                               song["original_artist"]):
            match = match_to_catalog(rec["recording_title"], rec["artist_name"], catalog)
            if match:
                rec["song_code"] = match["song"]["song_code"]
                all_recordings.append(rec)
            else:
                unmatched.append({**rec, "_dq_errors": ["no confident catalog match"]})

        for vid in youtube.extract_videos(song["song_title"], song["song_code"],
                                           song["original_artist"]):
            match = match_to_catalog(vid["video_title"], vid["artist_name"], catalog)
            if match:
                vid["song_code"] = match["song"]["song_code"]
                all_videos.append(vid)
            else:
                unmatched.append({**vid, "_dq_errors": ["no confident catalog match"]})
        time.sleep(0.5)

    recordings = dedupe_recordings(all_recordings)
    videos = dedupe_videos(all_videos)

    valid_recordings, bad_recordings = run_quality_gate(recordings, validate_recording)
    valid_videos, bad_videos = run_quality_gate(videos, validate_video)

    conn = get_connection()
    try:
        load_songs(conn, catalog)
        load_recordings(conn, valid_recordings)
        load_videos(conn, valid_videos)
        load_quarantine(conn, "recordings", bad_recordings)
        load_quarantine(conn, "youtube_videos", bad_videos)
        load_quarantine(conn, "unmatched", unmatched)
        log_dq_run(conn, "recordings", len(valid_recordings), len(bad_recordings))
        log_dq_run(conn, "youtube_videos", len(valid_videos), len(bad_videos))
        log_dq_run(conn, "unmatched", 0, len(unmatched))
    finally:
        conn.close()

    logger.info(
        "Run complete: %d recordings, %d videos loaded; %d unmatched, %d quarantined",
        len(valid_recordings), len(valid_videos), len(unmatched),
        len(bad_recordings) + len(bad_videos),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Song catalog data pipeline")
    parser.add_argument("--catalog", required=True, help="Path to internal catalog CSV")
    parser.add_argument("--mode", choices=["full", "incremental"], default="full")
    parser.add_argument("--limit", type=int, default=None,
                         help="Only process the first N songs (useful for testing / saving API quota)")
    args = parser.parse_args()
    run_pipeline(args.catalog, limit=args.limit)


if __name__ == "__main__":
    main()