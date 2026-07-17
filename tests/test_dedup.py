from src.transform.dedup import dedupe_recordings, dedupe_videos


def test_dedupe_recordings_keeps_latest_ingested():
    rows = [
        {"isrc": "UKU932330667", "recording_title": "old", "ingested_at": "2026-07-01T00:00:00"},
        {"isrc": "UKU932330667", "recording_title": "new", "ingested_at": "2026-07-10T00:00:00"},
    ]
    result = dedupe_recordings(rows)
    assert len(result) == 1
    assert result[0]["recording_title"] == "new"


def test_dedupe_recordings_drops_rows_without_isrc():
    rows = [{"isrc": None, "recording_title": "no isrc"}]
    result = dedupe_recordings(rows)
    assert result == []


def test_dedupe_videos_by_video_id():
    rows = [
        {"video_id": "abc123", "video_title": "v1", "ingested_at": "2026-07-01"},
        {"video_id": "abc123", "video_title": "v1 dup", "ingested_at": "2026-07-01"},
        {"video_id": "xyz789", "video_title": "v2", "ingested_at": "2026-07-01"},
    ]
    result = dedupe_videos(rows)
    assert len(result) == 2
