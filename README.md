# Song Catalog Data Pipeline

Technical test — Data Engineer. Automates retrieval, cleaning, and storage of
song and video metadata from Spotify and YouTube, matched against an internal
song catalog, so analysts can answer:

- How many YouTube videos does each song have?
- How many ISRC recordings does each song have on Spotify?

## Architecture

```
Spotify API ──┐
YouTube API ──┼──▶ Orchestration (Airflow) ──▶ Landing zone (raw JSON, immutable)
Internal catalog ┘                                    │
                                                       ▼
                        Transform: normalize, fuzzy-match to catalog, dedup
                                                       │
                                                       ▼
                        Data quality gate (validate, quarantine bad rows)
                                                       │
                                                       ▼
                   Warehouse: songs / recordings / youtube_videos
                                                       │
                                                       ▼
                        Serving views ──▶ Analysts / BI dashboards
```

## Project layout

```
song-catalog-pipeline/
├── src/
│   ├── extract/          # Spotify + YouTube API clients
│   ├── transform/        # normalization, fuzzy matching, deduplication
│   ├── quality/          # validation / data-quality gate
│   ├── load/             # warehouse loader (idempotent upsert)
│   ├── utils/            # config + logging
│   └── main.py           # pipeline entrypoint (extract -> transform -> quality -> load)
├── sql/
│   ├── ddl/               # table definitions
│   └── queries/           # business-question queries / serving views
├── orchestration/dags/    # Airflow DAG
├── tests/                 # pytest unit tests
└── data/                  # local landing zone
```

## Requirements

- PostgreSQL (local dev via `docker-compose up`, or point `DATABASE_URL` at any Postgres-compatible warehouse)
- A Spotify Developer app (client id/secret, client-credentials flow)
- A YouTube Data API v3 key

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env 
```

## Running locally

```bash
# 1. run postgre in dokcer compose
docker compose up -d

# 2. run the pipeline
python -m src.main --catalog data/song_catalog.csv --mode full --limit 10

# 3. answer the two business questions
psql "$DATABASE_URL" -f sql/queries/song_video_counts.sql
psql "$DATABASE_URL" -f sql/queries/song_isrc_counts.sql
```

## Testing

```bash
pytest tests/ -v
```

## Orchestration

`orchestration/dags/song_catalog_pipeline_dag.py` runs the pipeline on a daily
schedule with retries, alerting, and a data-quality gate task.