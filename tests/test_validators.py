from src.quality.validators import (
    row_count_anomaly, run_quality_gate, validate_recording, validate_video,
)


def test_validate_recording_valid_row():
    row = {
        "isrc": "UKU932330667", "song_code": 1, "recording_title": "Andaikan",
        "release_date": "2020-01-01",
    }
    result = validate_recording(row)
    assert result.is_valid
    assert result.errors == []


def test_validate_recording_bad_isrc():
    row = {"isrc": "not-an-isrc", "song_code": 1, "recording_title": "x"}
    result = validate_recording(row)
    assert not result.is_valid
    assert any("ISRC" in e for e in result.errors)


def test_validate_recording_missing_song_code():
    row = {"isrc": "UKU932330667", "song_code": None, "recording_title": "x"}
    result = validate_recording(row)
    assert not result.is_valid
    assert any("song_code" in e for e in result.errors)


def test_validate_video_missing_fields():
    result = validate_video({"video_id": "abc"})
    assert not result.is_valid
    assert len(result.errors) == 3


def test_run_quality_gate_splits_valid_and_quarantined():
    rows = [
        {"isrc": "UKU932330667", "song_code": 1, "recording_title": "ok"},
        {"isrc": "bad", "song_code": 1, "recording_title": "bad"},
    ]
    valid, quarantined = run_quality_gate(rows, validate_recording)
    assert len(valid) == 1
    assert len(quarantined) == 1
    assert "_dq_errors" in quarantined[0]


def test_row_count_anomaly_detects_large_drop():
    assert row_count_anomaly(today_count=50, historical_avg=100) is True


def test_row_count_anomaly_ignores_small_drop():
    assert row_count_anomaly(today_count=90, historical_avg=100) is False
