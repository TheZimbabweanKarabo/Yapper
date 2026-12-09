from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SegmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    index: int
    start_seconds: float
    end_seconds: float
    text: str
    speaker: str | None = None


class RecordingSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    category: str
    dialect: str | None = None
    language: str | None = None
    language_probability: float | None = None
    duration_seconds: float
    size_bytes: int
    audio_format: str
    created_at: datetime
    processing_seconds: float | None = None
    excerpt: str
    has_audio: bool
    segment_count: int


class RecordingDetail(RecordingSummary):
    transcript_text: str
    translation_text: str | None = None
    waveform: list[float] | None = None
    segments: list[SegmentOut] = Field(default_factory=list)


class CategoryFacet(BaseModel):
    key: str
    label: str
    count: int


class RecordingListOut(BaseModel):
    items: list[RecordingSummary]
    total: int
    limit: int
    offset: int
    categories: list[CategoryFacet]


class StatsOut(BaseModel):
    recordings_count: int
    total_duration_seconds: float
    total_size_bytes: int
    dialect_count: int
    average_processing_seconds: float | None
    last_created_at: datetime | None
    categories: list[CategoryFacet]


class AppInfo(BaseModel):
    name: str
    version: str
    model_label: str


class UserInfo(BaseModel):
    name: str
    role: str


class ModelInfo(BaseModel):
    name: str
    device: str
    compute_type: str


class FeaturesInfo(BaseModel):
    transcription: bool = True
    translation: bool = True
    live_transcription: bool = False
    diarization: bool = False
    punctuation: bool = False


class LimitsInfo(BaseModel):
    max_upload_mb: int
    allowed_suffixes: list[str]


class ConfigOut(BaseModel):
    app: AppInfo
    user: UserInfo
    model: ModelInfo
    profiles: list[str]
    categories: list[str]
    active_profile: str
    features: FeaturesInfo
    limits: LimitsInfo
