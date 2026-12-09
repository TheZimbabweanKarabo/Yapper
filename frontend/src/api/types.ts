export type Segment = {
  index: number
  start_seconds: number
  end_seconds: number
  text: string
  speaker: string | null
}

export type RecordingSummary = {
  id: string
  title: string
  category: string
  dialect: string | null
  language: string | null
  language_probability: number | null
  duration_seconds: number
  size_bytes: number
  audio_format: string
  created_at: string
  processing_seconds: number | null
  excerpt: string
  has_audio: boolean
  segment_count: number
}

export type RecordingDetail = RecordingSummary & {
  transcript_text: string
  translation_text: string | null
  waveform: number[] | null
  segments: Segment[]
}

export type CategoryFacet = {
  key: string
  label: string
  count: number
}

export type RecordingList = {
  items: RecordingSummary[]
  total: number
  limit: number
  offset: number
  categories: CategoryFacet[]
}

export type Stats = {
  recordings_count: number
  total_duration_seconds: number
  total_size_bytes: number
  dialect_count: number
  average_processing_seconds: number | null
  last_created_at: string | null
  categories: CategoryFacet[]
}

export type AppConfig = {
  app: { name: string; version: string; model_label: string }
  user: { name: string; role: string }
  model: { name: string; device: string; compute_type: string }
  profiles: string[]
  categories: string[]
  active_profile: string
  features: {
    transcription: boolean
    translation: boolean
    live_transcription: boolean
    diarization: boolean
    punctuation: boolean
  }
  limits: { max_upload_mb: number; allowed_suffixes: string[] }
}
