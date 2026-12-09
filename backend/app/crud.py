import json
from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Recording, Segment


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _recording_query() -> Select[tuple[Recording]]:
    return select(Recording).options(selectinload(Recording.segments))


def list_recordings(
    db: Session,
    *,
    search: str | None = None,
    category: str | None = None,
    sort: str = "newest",
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Recording], int]:
    stmt = _recording_query()
    count_stmt = select(func.count(Recording.id))

    if category and category != "All":
        stmt = stmt.where(Recording.category == category)
        count_stmt = count_stmt.where(Recording.category == category)
    if search:
        pattern = f"%{_escape_like(search.strip().lower())}%"
        search_clause = or_(
            func.lower(Recording.title).like(pattern, escape="\\"),
            func.lower(Recording.transcript_text).like(pattern, escape="\\"),
            func.lower(Recording.translation_text).like(pattern, escape="\\"),
            func.lower(func.coalesce(Recording.dialect, "")).like(pattern, escape="\\"),
        )
        stmt = stmt.where(search_clause)
        count_stmt = count_stmt.where(search_clause)

    total = db.scalar(count_stmt) or 0
    order = Recording.created_at.desc() if sort != "oldest" else Recording.created_at.asc()
    stmt = stmt.order_by(order, Recording.id.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt).all()), int(total)


def get_recording(db: Session, recording_id: str) -> Recording | None:
    stmt = _recording_query().where(Recording.id == recording_id)
    return db.scalar(stmt)


def delete_recording(db: Session, recording: Recording) -> None:
    db.delete(recording)
    db.commit()


def category_facets(db: Session) -> list[dict[str, int | str]]:
    rows = db.execute(
        select(Recording.category, func.count(Recording.id))
        .group_by(Recording.category)
        .order_by(Recording.category.asc())
    ).all()
    counts = {category: int(count) for category, count in rows}
    total = sum(counts.values())
    facets: list[dict[str, int | str]] = [{"key": "All", "label": "All", "count": total}]
    for category, count in counts.items():
        facets.append({"key": category, "label": category, "count": count})
    return facets


def stats(db: Session) -> dict:
    total, total_duration, total_size, avg_processing, last_created_at = db.execute(
        select(
            func.count(Recording.id),
            func.coalesce(func.sum(Recording.duration_seconds), 0.0),
            func.coalesce(func.sum(Recording.size_bytes), 0),
            func.avg(Recording.processing_seconds),
            func.max(Recording.created_at),
        )
    ).one()
    dialect_count = db.scalar(select(func.count(func.distinct(Recording.dialect))).where(Recording.dialect.is_not(None))) or 0
    return {
        "recordings_count": int(total or 0),
        "total_duration_seconds": float(total_duration or 0.0),
        "total_size_bytes": int(total_size or 0),
        "dialect_count": int(dialect_count),
        "average_processing_seconds": float(avg_processing) if avg_processing is not None else None,
        "last_created_at": last_created_at,
        "categories": category_facets(db),
    }


def create_recording(db: Session, recording: Recording, segments: list[Segment]) -> Recording:
    recording.segments = segments
    db.add(recording)
    db.commit()
    db.refresh(recording)
    return recording


def recording_to_summary(recording: Recording) -> dict:
    transcript = recording.transcript_text.strip()
    excerpt = transcript[:160].strip()
    if len(transcript) > 160:
        excerpt = f"{excerpt}..."
    return {
        "id": recording.id,
        "title": recording.title,
        "category": recording.category,
        "dialect": recording.dialect,
        "language": recording.language,
        "language_probability": recording.language_probability,
        "duration_seconds": recording.duration_seconds,
        "size_bytes": recording.size_bytes,
        "audio_format": recording.audio_format,
        "created_at": recording.created_at,
        "processing_seconds": recording.processing_seconds,
        "excerpt": excerpt,
        "has_audio": recording.has_audio,
        "segment_count": len(recording.segments),
    }


def recording_to_detail(recording: Recording) -> dict:
    data = recording_to_summary(recording)
    data.update(
        {
            "transcript_text": recording.transcript_text,
            "translation_text": recording.translation_text,
            "waveform": json.loads(recording.waveform) if recording.waveform else None,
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
    )
    return data
