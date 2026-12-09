import importlib
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    seed_file = Path(__file__).resolve().parents[1] / "seed" / "recordings.json"
    monkeypatch.setenv("DATA_DIR", str(data_dir))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{data_dir / 'test.db'}")
    monkeypatch.setenv("SEED_FILE", str(seed_file))
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5173")

    for name in [
        "app.config",
        "app.db",
        "app.models",
        "app.schemas",
        "app.storage",
        "app.transcription",
        "app.crud",
        "app.seed",
        "app.main",
    ]:
        sys.modules.pop(name, None)

    importlib.import_module("app.config")
    importlib.import_module("app.db")
    importlib.import_module("app.models")
    importlib.import_module("app.schemas")
    importlib.import_module("app.storage")
    transcription = importlib.import_module("app.transcription")
    importlib.import_module("app.crud")
    importlib.import_module("app.seed")
    main = importlib.import_module("app.main")

    monkeypatch.setattr(transcription, "get_model", lambda: None)

    with TestClient(main.app) as c:
        yield c, main, transcription
