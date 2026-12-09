from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

from app.config import settings

if TYPE_CHECKING:
    from faster_whisper import WhisperModel


@dataclass
class SegmentResult:
    index: int
    start_seconds: float
    end_seconds: float
    text: str


@dataclass
class Transcription:
    text: str
    detected_language: str | None
    language_probability: float | None
    duration_seconds: float
    segments: list[SegmentResult]


@lru_cache(maxsize=1)
def get_model():
    """Load once on first use so health checks do not download model weights."""
    from faster_whisper import WhisperModel

    return WhisperModel(
        settings.model_size,
        device=settings.device,
        compute_type=settings.compute_type,
    )


def transcribe_file(
    path: Path,
    language: str | None = None,
    task: str = "transcribe",
) -> Transcription:
    segments_iter, info = get_model().transcribe(
        str(path),
        language=language,
        task=task,
        beam_size=5,
        vad_filter=True,
    )
    segments: list[SegmentResult] = []
    for i, segment in enumerate(segments_iter):
        text = segment.text.strip()
        if not text:
            continue
        segments.append(
            SegmentResult(
                index=len(segments),
                start_seconds=float(segment.start),
                end_seconds=float(segment.end),
                text=text,
            )
        )
    text = " ".join(segment.text for segment in segments).strip()
    return Transcription(
        text=text,
        detected_language=info.language,
        language_probability=info.language_probability,
        duration_seconds=float(info.duration or 0.0),
        segments=segments,
    )
