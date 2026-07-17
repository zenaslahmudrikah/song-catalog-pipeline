"""
Deduplication on keys
"""
from typing import List


def dedupe_by_key(rows: List[dict], key: str, tiebreaker: str = "ingested_at") -> List[dict]:
    seen: dict = {}
    dropped = 0
    for row in rows:
        k = row.get(key)
        if k is None:
            continue 
        if k not in seen or row.get(tiebreaker, "") >= seen[k].get(tiebreaker, ""):
            if k in seen:
                dropped += 1
            seen[k] = row
        else:
            dropped += 1
    return list(seen.values())


def dedupe_recordings(rows: List[dict]) -> List[dict]:
    return dedupe_by_key(rows, key="isrc")


def dedupe_videos(rows: List[dict]) -> List[dict]:
    return dedupe_by_key(rows, key="video_id")
