# Project Whisper backend

Starter backend for the Setswana speech-to-text demo. The API and dataset tools use Python so the team can work in one language.

## Stack

- Python 3.12
- FastAPI for the HTTP API and interactive `/docs` page
- faster-whisper for local CPU/GPU transcription
- SQLite + SQLAlchemy for persisted recordings/transcripts
- CSV manifests and scripts for dataset validation/splitting and word error rate (WER) evaluation
- Docker Compose for a repeatable local demo

The inference endpoint uses the multilingual `small` checkpoint by default and automatic language detection. Whisper's Setswana performance must be measured against the team's labeled validation recordings before selecting a fine-tuning plan.

## Run locally

Use Python 3.12. Install FFmpeg, then run:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs`. The first transcription downloads model weights; this can take time and needs network access. For a smaller model use `WHISPER_MODEL=base`.

## Run with Docker

```bash
docker compose up --build
```

The first launch downloads and caches the model. Health check: `GET /health`.

## API

- `POST /api/v1/transcribe` — multipart form `file` plus optional `language`, `translate`, `title`, `category`, `dialect`. Stores the audio file, transcript, segments, and optional English translation.
- `GET /api/v1/recordings` — list recordings with `search`, `category`, `sort`, `limit`, `offset`.
- `GET /api/v1/recordings/{id}` — recording detail.
- `GET /api/v1/recordings/{id}/audio` — stored audio (supports byte ranges).
- `GET /api/v1/recordings/{id}/export?format=txt|srt|json` — transcript export.
- `DELETE /api/v1/recordings/{id}` — delete recording and stored audio.
- `GET /api/v1/stats` — aggregate stats for the frontend.
- `GET /api/v1/config` — frontend config (model/user/profiles/features/limits).

Supported uploads: WAV, MP3, M4A, OGG, FLAC, WEBM, MP4. Uploads are limited to `MAX_UPLOAD_MB` (default 25).

`POST /api/v1/transcribe` now persists recordings and returns the full recording detail. Do not put private or non-consented recordings into the demo.

## Dataset pipeline

Keep raw recordings outside Git. Prepare a CSV manifest with `audio_path,text` columns; paths are relative to the audio root. Example:

```csv
audio_path,text
speaker-001/clip-001.wav,"Dumelang, lo kae?"
speaker-002/clip-002.wav,Ke a leboga.
```

Validate files and create a reproducible split:

```bash
python pipeline/prepare_dataset.py manifest.csv --audio-root /path/to/recordings --output-dir data/processed
```

The script checks paths and transcripts, normalizes whitespace, and writes `train.csv` and `validation.csv`. Record speaker IDs and ensure speakers do not leak across splits when preparing real evaluation data; this starter split is row-random and should only be used for initial smoke checks.

To score model outputs, make two CSVs with a `text` column in matching row order and run:

```bash
python pipeline/evaluate_transcripts.py references.csv hypotheses.csv
```

WER is reported after lowercasing, Unicode NFC normalization, and punctuation removal. Agree on Setswana normalization conventions with the team before comparing model versions.
