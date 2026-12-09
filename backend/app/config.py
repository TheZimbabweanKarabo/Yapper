import os
from dataclasses import dataclass, field
from pathlib import Path


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    model_size: str = os.getenv("WHISPER_MODEL", "small")
    device: str = os.getenv("WHISPER_DEVICE", "cpu")
    compute_type: str = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "25"))
    data_dir: Path = Path(os.getenv("DATA_DIR", "./data"))
    database_url: str = os.getenv("DATABASE_URL", "")
    cors_origins: list[str] = field(default_factory=list)
    seed_file: Path = Path(
        os.getenv("SEED_FILE", str(Path(__file__).resolve().parent.parent / "seed" / "recordings.json"))
    )
    seed_on_startup: bool = _as_bool(os.getenv("SEED_ON_STARTUP"), True)
    app_name: str = os.getenv("APP_NAME", "Yapper")
    app_version: str = os.getenv("APP_VERSION", "v3-STT")
    model_label: str = os.getenv("APP_MODEL_LABEL", "Setswana Whisper")
    user_name: str = os.getenv("APP_USER_NAME", "Daniel")
    user_role: str = os.getenv("APP_USER_ROLE", "Acoustic Lead")
    active_profile: str = os.getenv("APP_ACTIVE_PROFILE", "Sengwaketse (Southern - Active)")
    profiles: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.data_dir = self.data_dir.resolve()
        if not self.database_url:
            self.database_url = f"sqlite:///{self.data_dir / 'yapper.db'}"
        origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        self.cors_origins = _split_csv(origins)
        if not self.profiles:
            self.profiles = [
                "Sengwaketse (Southern - Active)",
                "Setawana (Northern)",
                "Sekgatla (Kgatleng)",
                "Rolong (Barolong)",
                "Code-Switching (Setswana / English)",
            ]
        if not self.categories:
            self.categories = [
                "Kgotla",
                "Radio Broadcasts",
                "Traditional",
                "Healthcare & Clinical",
                "Uploads",
            ]

    @property
    def audio_dir(self) -> Path:
        return self.data_dir / "audio"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


settings = Settings()
