import { createContext, useContext, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useConfig, useTranscribe } from '../../api/queries'
import './Upload.css'

type UploadContextValue = {
  openUpload: () => void
}

const UploadContext = createContext<UploadContextValue>({ openUpload: () => {} })

// eslint-disable-next-line react-refresh/only-export-components
export function useUpload() {
  return useContext(UploadContext)
}

export function UploadProvider({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [title, setTitle] = useState('')
  const [category, setCategory] = useState('Uploads')
  const [dialect, setDialect] = useState('')
  const [translate, setTranslate] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const { data: config } = useConfig()
  const transcribe = useTranscribe()
  const navigate = useNavigate()

  const categories = config?.categories ?? ['Uploads']
  const profiles = config?.profiles ?? []

  const openUpload = () => {
    setOpen(true)
    setError(null)
  }

  const close = () => {
    if (transcribe.isPending) return
    setOpen(false)
    setFile(null)
    setTitle('')
    setCategory('Uploads')
    setDialect('')
    setTranslate(false)
    setError(null)
  }

  const onFile = (f: File | null) => {
    setFile(f)
    if (f && !title) setTitle(f.name.replace(/\.[^.]+$/, ''))
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) {
      setError('Select an audio file')
      return
    }
    setError(null)
    try {
      const result = await transcribe.mutateAsync({
        file,
        title: title || undefined,
        category,
        dialect: dialect || undefined,
        translate,
      })
      setOpen(false)
      setFile(null)
      setTitle('')
      setTranslate(false)
      navigate(`/history?id=${encodeURIComponent(result.id)}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
    }
  }

  const value = useMemo(() => ({ openUpload }), [])

  return (
    <UploadContext.Provider value={value}>
      {children}
      {open && (
        <div className="upload-backdrop" role="dialog" aria-modal="true">
          <form className="upload-modal" onSubmit={submit}>
            <div className="upload-head">
              <div>
                <span className="upload-kicker">AUDIO INGEST</span>
                <h2>Upload &amp; Transcribe</h2>
                <p>Audio is saved and transcribed by the backend.</p>
              </div>
              <button type="button" className="upload-close" onClick={close} aria-label="Close">×</button>
            </div>

            <label className="upload-field">
              <span>Audio file</span>
              <input
                type="file"
                accept={config?.limits.allowed_suffixes.join(',') ?? '.wav,.mp3,.m4a,.ogg,.flac,.webm,.mp4'}
                onChange={(e) => onFile(e.target.files?.[0] ?? null)}
              />
              <small>Max {config?.limits.max_upload_mb ?? 25} MB</small>
            </label>

            <label className="upload-field">
              <span>Title</span>
              <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Recording title" />
            </label>

            <div className="upload-row">
              <label className="upload-field">
                <span>Category</span>
                <select value={category} onChange={(e) => setCategory(e.target.value)}>
                  {categories.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </label>
              <label className="upload-field">
                <span>Dialect / profile</span>
                <select value={dialect} onChange={(e) => setDialect(e.target.value)}>
                  <option value="">Auto / unspecified</option>
                  {profiles.map((p) => <option key={p} value={p}>{p}</option>)}
                </select>
              </label>
            </div>

            <label className="upload-check">
              <input
                type="checkbox"
                checked={translate}
                onChange={(e) => setTranslate(e.target.checked)}
                disabled={!config?.features.translation}
              />
              <span>Generate English translation (Whisper)</span>
            </label>

            {error && <p className="upload-error">{error}</p>}

            <div className="upload-actions">
              <button type="button" className="upload-btn" onClick={close} disabled={transcribe.isPending}>Cancel</button>
              <button type="submit" className="upload-btn upload-btn--primary" disabled={transcribe.isPending || !file}>
                {transcribe.isPending ? 'Transcribing…' : 'Upload & Transcribe'}
              </button>
            </div>
          </form>
        </div>
      )}
    </UploadContext.Provider>
  )
}
