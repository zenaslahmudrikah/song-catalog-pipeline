CREATE TABLE IF NOT EXISTS songs (
    song_code        INTEGER PRIMARY KEY,
    song_title       TEXT NOT NULL,
    original_artist  TEXT,
    created_at       TIMESTAMP DEFAULT now(),
    updated_at       TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS recordings (
    isrc              VARCHAR(12) PRIMARY KEY,
    song_code         INTEGER NOT NULL REFERENCES songs(song_code),
    artist_name       TEXT,
    recording_title   TEXT NOT NULL,
    album             TEXT,
    release_date      DATE,
    label             TEXT,
    spotify_track_id  TEXT,
    source            TEXT DEFAULT 'spotify',
    ingested_at       TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS youtube_videos (
    video_id      VARCHAR(20) PRIMARY KEY,
    song_code     INTEGER NOT NULL REFERENCES songs(song_code),
    channel_id    TEXT NOT NULL,
    video_title   TEXT NOT NULL,
    artist_name   TEXT,
    published_at  TIMESTAMP,
    ingested_at   TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS unmatched_records (
    id              SERIAL PRIMARY KEY,
    source          TEXT NOT NULL,
    raw_payload     JSONB NOT NULL,
    dq_errors       TEXT[] NOT NULL DEFAULT '{}',
    quarantined_at  TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS dq_run_log (
    id                SERIAL PRIMARY KEY,
    run_date          DATE NOT NULL DEFAULT current_date,
    source            TEXT NOT NULL,
    valid_count       INTEGER NOT NULL,
    quarantined_count INTEGER NOT NULL,
    created_at        TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_recordings_song_code ON recordings(song_code);
CREATE INDEX IF NOT EXISTS idx_videos_song_code ON youtube_videos(song_code);
CREATE INDEX IF NOT EXISTS idx_unmatched_source ON unmatched_records(source);
