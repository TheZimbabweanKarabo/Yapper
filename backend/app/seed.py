import json
import logging
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from app.config import settings
from app.db import Base, SessionLocal, engine
from app.models import Recording, Segment

logger = logging.getLogger(__name__)


def _load_seed_data(seed_file: Path) -> list[dict] | None:
    try:
        raw = seed_file.read_text()
    except FileNotFoundError:
        logger.warning("Seed file not found at %s; skipping startup seed", seed_file)
        return None
    except OSError:
        logger.exception("Could not read seed file at %s; skipping startup seed", seed_file)
        return None

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        logger.exception("Seed file at %s is not valid JSON; skipping startup seed", seed_file)
        return None

    if not isinstance(data, list):
        logger.warning("Seed file at %s must contain a JSON array; skipping startup seed", seed_file)
        return None
    return data


def seed_db(*, force: bool = False) -> int:
    if not force and not settings.seed_on_startup:
        logger.info("Startup seeding disabled; skipping")
        return 0

    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.audio_dir.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        existing = db.scalar(select(Recording.id).limit(1))
        if existing and not force:
            return 0

        data = _load_seed_data(Path(settings.seed_file))
        if data is None:
            return 0

        if force:
            db.query(Segment).delete()
            db.query(Recording).delete()
            db.commit()
        count = 0
        for item in data:
            if not isinstance(item, dict):
                logger.warning("Skipping invalid seed record (expected object): %r", item)
                continue
            try:
                created_at = item["created_at"]
                if isinstance(created_at, str):
                    created_at = datetime.fromisoformat(created_at)
                recording = Recording(
                    id=item["id"],
                    title=item["title"],
                    category=item["category"],
                    dialect=item.get("dialect"),
                    original_filename=item.get("original_filename", f"{item['id']}.wav"),
                    audio_filename=item.get("audio_filename"),
                    audio_format=item.get("audio_format", "wav"),
                    size_bytes=item.get("size_bytes", 0),
                    duration_seconds=item.get("duration_seconds", 0.0),
                    language=item.get("language", "tn"),
                    language_probability=item.get("language_probability"),
                    model_name=item.get("model_name", "seed"),
                    processing_seconds=item.get("processing_seconds"),
                    transcript_text=item.get("transcript_text", ""),
                    translation_text=item.get("translation_text"),
                    waveform=json.dumps(item["waveform"]) if item.get("waveform") else None,
                    created_at=created_at,
                )
                recording.segments = [
                    Segment(
                        index=s["index"],
                        start_seconds=s["start_seconds"],
                        end_seconds=s["end_seconds"],
                        text=s["text"],
                        speaker=s.get("speaker"),
                    )
                    for s in item.get("segments", [])
                ]
            except Exception:
                logger.exception("Skipping invalid seed record: %r", item.get("id", item))
                continue
            db.add(recording)
            count += 1
        db.commit()
        return count


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    inserted = seed_db(force=args.force)
    print(f"Seeded {inserted} recordings")
