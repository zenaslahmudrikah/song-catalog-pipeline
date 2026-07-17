"""
Data validator
"""
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, List, Tuple

ISRC_PATTERN = re.compile(r"^[A-Z]{2}[A-Z0-9]{3}\d{2}\d{5}$")


@dataclass
class ValidationResult:
    is_valid: bool
    errors: List[str] = field(default_factory=list)


def validate_recording(row: dict) -> ValidationResult:
    errors = []

    isrc = row.get("isrc")
    if not isrc or not ISRC_PATTERN.match(isrc):
        errors.append(f"invalid or missing ISRC: {isrc!r}")

    if not row.get("song_code"):
        errors.append("missing song_code (failed catalog match)")

    if not row.get("recording_title"):
        errors.append("missing recording_title")

    release_date = row.get("release_date")
    if release_date:
        try:
            datetime.strptime(release_date[:10], "%Y-%m-%d")
        except ValueError:
            errors.append(f"invalid release_date format: {release_date!r}")

    return ValidationResult(is_valid=len(errors) == 0, errors=errors)


def validate_video(row: dict) -> ValidationResult:
    errors = []

    if not row.get("video_id"):
        errors.append("missing video_id")
    if not row.get("song_code"):
        errors.append("missing song_code (failed catalog match)")
    if not row.get("channel_id"):
        errors.append("missing channel_id")
    if not row.get("video_title"):
        errors.append("missing video_title")

    return ValidationResult(is_valid=len(errors) == 0, errors=errors)


def run_quality_gate(
    rows: List[dict], validator: Callable[[dict], ValidationResult]
) -> Tuple[List[dict], List[dict]]:
    valid, quarantined = [], []
    for row in rows:
        result = validator(row)
        if result.is_valid:
            valid.append(row)
        else:
            row = {**row, "_dq_errors": result.errors}
            quarantined.append(row)
    return valid, quarantined


def row_count_anomaly(today_count: int, historical_avg: float, drop_threshold: float = 0.3) -> bool:
    if historical_avg <= 0:
        return False
    drop_ratio = (historical_avg - today_count) / historical_avg
    return drop_ratio > drop_threshold
