import json
import math
import subprocess
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.config import settings

ALLOWED_SUFFIXES = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm", ".mp4"}


def ensure_storage() -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.audio_dir.mkdir(parents=True, exist_ok=True)


def safe_title(value: str | None, fallback: str) -> str:
    title = (value or "").strip() or fallback
    return title[:120]


def save_upload(file: UploadFile) -> tuple[Path, str, int, str]:
    suffix = Path(file.filename or "audio").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="Unsupported audio file type")

    ensure_storage()
    path = settings.audio_dir / f"{uuid.uuid4()}{suffix}"
    size = 0
    try:
        with path.open("wb") as handle:
            while chunk := file.file.read(1024 * 1024):
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"Audio exceeds the {settings.max_upload_mb} MB upload limit",
                    )
                handle.write(chunk)
    except Exception:
        path.unlink(missing_ok=True)
        raise

    if size == 0:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Audio file is empty")

    original = Path(file.filename or f"audio{suffix}").name[:255]
    return path, original, size, suffix.lstrip(".")


def delete_file(path: Path | None) -> None:
    if path is not None:
        path.unlink(missing_ok=True)


def audio_path(filename: str | None) -> Path | None:
    if not filename:
        return None
    return settings.audio_dir / filename


def compute_waveform(path: Path, buckets: int = 90) -> list[float] | None:
    try:
        proc = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(path),
                "-ac",
                "1",
                "-ar",
                "8000",
                "-f",
                "s16le",
                "-",
            ],
            check=True,
            capture_output=True,
        )
    except Exception:
        return None

    data = proc.stdout
    if not data:
        return None
    sample_count = len(data) // 2
    if sample_count == 0:
        return None

    bucket_size = max(1, math.ceil(sample_count / buckets))
    peaks: list[float] = []
    for i in range(0, sample_count, bucket_size):
        end = min(sample_count, i + bucket_size)
        peak = 0
        for j in range(i, end):
            value = int.from_bytes(data[j * 2 : j * 2 + 2], "little", signed=True)
            peak = max(peak, abs(value))
        peaks.append(min(100.0, (peak / 32768.0) * 100.0))
        if len(peaks) == buckets:
            break

    max_peak = max(peaks) if peaks else 0.0
    if max_peak > 0:
        peaks = [round((p / max_peak) * 100.0, 2) for p in peaks]
    return peaks


def dumps_waveform(path: Path) -> str | None:
    peaks = compute_waveform(path)
    if peaks is None:
        return None
    return json.dumps(peaks)
