import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, Response
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app import crud
from app.config import settings
from app.db import Base, engine, get_db
from app.models import Recording, Segment
from app.schemas import ConfigOut, RecordingDetail, RecordingListOut, StatsOut
from app.seed import seed_db
from app.storage import ALLOWED_SUFFIXES, audio_path, delete_file, dumps_waveform, ensure_storage, safe_title, save_upload
from app.transcription import transcribe_file

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_storage()
    Base.metadata.create_all(bind=engine)
    try:
        seeded = seed_db()
        if seeded:
            logger.info("Seeded %s recordings", seeded)
    except Exception:
        logger.exception("Startup seed failed; continuing without seed data")
    yield


app = FastAPI(
    title="Setswana Whisper API",
    description="Speech-to-text API for the Project Whisper demo.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _as_bool(value: bool | str | None) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return value.lower() in {"1", "true", "yes", "on"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/config", response_model=ConfigOut)
def get_config() -> ConfigOut:
    return ConfigOut(
        app={"name": settings.app_name, "version": settings.app_version, "model_label": settings.model_label},
        user={"name": settings.user_name, "role": settings.user_role},
        model={"name": settings.model_size, "device": settings.device, "compute_type": settings.compute_type},
        profiles=settings.profiles,
        categories=settings.categories,
        active_profile=settings.active_profile,
        features={
            "transcription": True,
            "translation": True,
            "live_transcription": False,
            "diarization": False,
            "punctuation": False,
        },
        limits={"max_upload_mb": settings.max_upload_mb, "allowed_suffixes": sorted(ALLOWED_SUFFIXES)},
    )


@app.get("/api/v1/stats", response_model=StatsOut)
def get_stats(db: Session = Depends(get_db)) -> StatsOut:
    return StatsOut(**crud.stats(db))


@app.get("/api/v1/recordings", response_model=RecordingListOut)
def list_recordings(
    search: str | None = None,
    category: str | None = None,
    sort: str = Query(default="newest", pattern="^(newest|oldest)$"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> RecordingListOut:
    items, total = crud.list_recordings(db, search=search, category=category, sort=sort, limit=limit, offset=offset)
    return RecordingListOut(
        items=[crud.recording_to_summary(r) for r in items],
        total=total,
        limit=limit,
        offset=offset,
        categories=crud.category_facets(db),
    )


@app.get("/api/v1/recordings/{recording_id}", response_model=RecordingDetail)
def get_recording(recording_id: str, db: Session = Depends(get_db)) -> RecordingDetail:
    recording = crud.get_recording(db, recording_id)
    if recording is None:
        raise HTTPException(status_code=404, detail="Recording not found")
    return RecordingDetail(**crud.recording_to_detail(recording))


@app.delete("/api/v1/recordings/{recording_id}")
def delete_recording(recording_id: str, db: Session = Depends(get_db)) -> dict[str, bool]:
    recording = crud.get_recording(db, recording_id)
    if recording is None:
        raise HTTPException(status_code=404, detail="Recording not found")
    path = audio_path(recording.audio_filename)
    crud.delete_recording(db, recording)
    delete_file(path)
    return {"deleted": True}


@app.get("/api/v1/recordings/{recording_id}/audio")
def get_audio(recording_id: str, request: Request, db: Session = Depends(get_db)) -> Response:
    recording = crud.get_recording(db, recording_id)
    if recording is None:
        raise HTTPException(status_code=404, detail="Recording not found")
    path = audio_path(recording.audio_filename)
    if path is None or not path.exists():
        raise HTTPException(status_code=404, detail="Audio file not available")

    range_header = request.headers.get("range")
    if not range_header:
        return FileResponse(path, media_type="application/octet-stream", filename=recording.original_filename)

    file_size = path.stat().st_size
    try:
        units, _, rng = range_header.partition("=")
        if units != "bytes":
            raise ValueError
        start_s, _, end_s = rng.partition("-")
        start = int(start_s) if start_s else 0
        end = int(end_s) if end_s else file_size - 1
    except ValueError:
        raise HTTPException(status_code=416, detail="Invalid range")

    start = max(0, start)
    end = min(end, file_size - 1)
    if start > end:
        raise HTTPException(status_code=416, detail="Invalid range")

    with path.open("rb") as f:
        f.seek(start)
        data = f.read(end - start + 1)

    headers = {
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Accept-Ranges": "bytes",
        "Content-Length": str(len(data)),
    }
    return Response(content=data, status_code=206, media_type="application/octet-stream", headers=headers)


def _format_srt(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, milli = divmod(rem, 1000)
    return f"{h:02}:{m:02}:{s:02},{milli:03}"


@app.get("/api/v1/recordings/{recording_id}/export")
def export_recording(
    recording_id: str,
    format: str = Query(default="txt", pattern="^(txt|srt|json)$"),
    db: Session = Depends(get_db),
) -> Response:
    recording = crud.get_recording(db, recording_id)
    if recording is None:
        raise HTTPException(status_code=404, detail="Recording not found")

    base = Path(recording.original_filename).stem or recording.id
    if format == "json":
        payload = {
            "id": recording.id,
            "title": recording.title,
            "transcript": recording.transcript_text,
            "translation": recording.translation_text,
            "segments": [
                {
                    "index": s.index,
                    "start_seconds": s.start_seconds,
                    "end_seconds": s.end_seconds,
                    "text": s.text,
                    "speaker": s.speaker,
                }
                for s in recording.segments
            ],
        }
        return Response(
            content=json.dumps(payload, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{base}.json"'},
        )

    if format == "srt":
        lines: list[str] = []
        for i, s in enumerate(recording.segments, start=1):
            lines.append(str(i))
            lines.append(f"{_format_srt(s.start_seconds)} --> {_format_srt(s.end_seconds)}")
            lines.append(s.text)
            lines.append("")
        content = "\n".join(lines) if lines else "1\n00:00:00,000 --> 00:00:00,000\n\n"
        return PlainTextResponse(content, media_type="text/plain; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{base}.srt"'})

    return PlainTextResponse(
        recording.transcript_text,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{base}.txt"'},
    )


@app.post("/api/v1/transcribe", response_model=RecordingDetail, status_code=201)
async def transcribe(
    file: UploadFile = File(...),
    language: str | None = Form(default=None),
    translate: bool | str | None = Form(default=False),
    title: str | None = Form(default=None),
    category: str | None = Form(default=None),
    dialect: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> RecordingDetail:
    started = time.perf_counter()
    saved_path: Path | None = None
    try:
        saved_path, original_filename, size_bytes, audio_format = save_upload(file)
        result = await run_in_threadpool(transcribe_file, saved_path, language, "transcribe")
        translation_text = None
        if _as_bool(translate):
            translated = await run_in_threadpool(transcribe_file, saved_path, language, "translate")
            translation_text = translated.text or None

        waveform_json = dumps_waveform(saved_path)
        recording = Recording(
            title=safe_title(title, Path(original_filename).stem or "Untitled recording"),
            category=(category or "Uploads").strip()[:80] or "Uploads",
            dialect=(dialect or None),
            original_filename=original_filename,
            audio_filename=saved_path.name,
            audio_format=audio_format,
            size_bytes=size_bytes,
            duration_seconds=result.duration_seconds,
            language=result.detected_language,
            language_probability=result.language_probability,
            model_name=settings.model_size,
            processing_seconds=round(time.perf_counter() - started, 3),
            transcript_text=result.text,
            translation_text=translation_text,
            waveform=waveform_json,
        )
        segments = [
            Segment(index=s.index, start_seconds=s.start_seconds, end_seconds=s.end_seconds, text=s.text)
            for s in result.segments
        ]
        created = crud.create_recording(db, recording, segments)
        return RecordingDetail(**crud.recording_to_detail(created))
    except HTTPException:
        if saved_path is not None:
            delete_file(saved_path)
        raise
    except Exception as exc:
        if saved_path is not None:
            delete_file(saved_path)
        logger.exception("Transcription failed")
        raise HTTPException(status_code=500, detail="Transcription failed") from exc
    finally:
        await file.close()
