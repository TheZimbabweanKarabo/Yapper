import { useState } from "react";
import { useNavigate } from "react-router-dom";
import Aside from "./../../components/Aside/Aside";
import Header from "./../../components/Header/Header";
import { useConfig, useRecordings, useStats } from "../../api/queries";
import { useUpload } from "../../components/Upload/UploadProvider";
import { formatBytes, formatDurationLabel, formatHours } from "../../lib/format";
import "./Dashboard.css";

export default function Dashboard() {
  const { data: config } = useConfig();
  const { data: stats } = useStats();
  const [profile, setProfile] = useState<string | null>(null);
  const [filter, setFilter] = useState("All");
  const { openUpload } = useUpload();
  const navigate = useNavigate();

  const selectedProfile = profile ?? config?.active_profile ?? "";

  const { data: list, isLoading, error } = useRecordings({ limit: 3, category: filter, sort: "newest" });
  const recordings = list?.items ?? [];
  const categories = list?.categories ?? [{ key: "All", label: "All", count: stats?.recordings_count ?? 0 }];
  const profiles = config?.profiles ?? [];

  const featureToggles = [
    { id: "live", title: "Live Transcription", sub: "Browser capture (not enabled)", on: false, disabled: true },
    { id: "translate", title: "English Translation", sub: "Whisper translate on upload", on: !!config?.features.translation, disabled: true },
    { id: "diar", title: "Kgotla Diarization", sub: "Speaker diarization not enabled", on: false, disabled: true },
    { id: "punct", title: "Punctuation Restoration", sub: "Not enabled in backend", on: false, disabled: true },
  ];

  return (
    <div className="dash">
      <Aside />

      <div className="dash-main">
        <Header />

        <div className="dash-content">
          <section className="dash-card dash-hero">
            <div className="dash-hero-top">
              <div>
                <div className="dash-tag-row">
                  <span className="dash-pill-outline">NEURAL ACOUSTIC RIG</span>
                  <span className="dash-dot" />
                  <span className="dash-mono-sm">Backend API • {config?.model.device ?? "…"} • {config?.model.compute_type ?? ""}</span>
                </div>
                <h1 className="dash-title">Welcome back, {config?.user.name ?? "…"}</h1>
                <p className="dash-sub">{config?.app.model_label ?? "Speech-to-Text"} ({config?.model.name ?? "model"})</p>
              </div>
              <div className="dash-stats">
                <div className="dash-stat">
                  <span>Recordings</span>
                  <strong>{stats?.recordings_count ?? "—"}</strong>
                </div>
                <div className="dash-stat">
                  <span>Audio</span>
                  <strong>{stats ? formatHours(stats.total_duration_seconds) : "—"}</strong>
                </div>
                <div className="dash-stat">
                  <span>Model</span>
                  <strong>{config ? `${config.model.name} / ${config.model.compute_type}` : "—"}</strong>
                </div>
              </div>
            </div>

            <div className="dash-profile-head">
              <span className="dash-label">ACTIVE REGIONAL ACOUSTIC PROFILE</span>
              <span className="dash-mono-sm">Profile metadata (not model tuning)</span>
            </div>
            <div className="dash-chips">
              {profiles.map((p) => (
                <button
                  key={p}
                  type="button"
                  className={`dash-chip ${selectedProfile === p ? "dash-chip--active" : ""}`}
                  onClick={() => setProfile(p)}
                >
                  {selectedProfile === p && "• "}
                  {p}
                </button>
              ))}
              {profiles.length === 0 && <span className="dash-mono-sm">Loading profiles…</span>}
            </div>
          </section>

          <div className="dash-grid">
            <section className="dash-card dash-engine">
              <div className="dash-engine-head">
                <div>
                  <span className="dash-label dash-label--orange">STUDIO INPUT BUFFER</span>
                  <h2 className="dash-h2">LENTSWE AI ENGINE</h2>
                  <p className="dash-sub">Upload audio for backend transcription</p>
                </div>
                <span className="dash-badge">● Upload mode • Max {config?.limits.max_upload_mb ?? 25} MB</span>
              </div>

              <div className="dash-viz">
                <div className="dash-viz-head">
                  <span>▮ RECENT RECORDING PREVIEW</span>
                  <span>
                    {stats ? `${stats.recordings_count} files` : "—"} <b className="dash-orange">{stats ? formatBytes(stats.total_size_bytes) : ""}</b>
                  </span>
                </div>
                <div className="dash-bars">
                  {(recordings[0]?.id ? Array.from({ length: 24 }, (_, i) => ({ h: 20 + ((i * 13) % 70), c: i % 3 === 0 ? "orange" : i % 3 === 1 ? "blue" : "dim" })) : Array.from({ length: 24 }, () => ({ h: 12, c: "dim" as const }))).map((b, i) => (
                    <span
                      key={i}
                      className={`dash-bar dash-bar--${b.c}`}
                      style={{ height: `${b.h}%` }}
                    />
                  ))}
                </div>
                <div className="dash-viz-foot">
                  <span>{stats ? formatHours(stats.total_duration_seconds) : "00:00"} stored</span>
                  <span>NO LIVE CAPTURE</span>
                  <b className="dash-blue">UPLOAD READY</b>
                </div>
              </div>

              <div className="dash-actions">
                <button type="button" className="dash-start" onClick={openUpload}>
                  Upload Audio / Transcribe →
                </button>
                <button type="button" className="dash-upload" onClick={openUpload}>
                  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M7 18a5 5 0 0 1-.5-9.97A6 6 0 0 1 18 9a4 4 0 0 1 0 8" />
                    <path d="M12 12v8M9 15l3-3 3 3" />
                  </svg>
                  <span>
                    <strong>Upload Audio / Batch File</strong>
                    <em>{(config?.limits.allowed_suffixes ?? ["wav"]).join(", ").toUpperCase()} up to {config?.limits.max_upload_mb ?? 25} MB</em>
                  </span>
                </button>
              </div>

              <div className="dash-profile-head">
                <span className="dash-label">ACOUSTIC ENGINE PIPELINE TOGGLES</span>
                <span className="dash-mono-sm">Backend feature flags</span>
              </div>
              <div className="dash-toggles">
                {featureToggles.map((t) => (
                  <div key={t.id} className="dash-toggle">
                    <div>
                      <strong>{t.title}</strong>
                      <span>{t.sub}</span>
                    </div>
                    <button
                      type="button"
                      role="switch"
                      aria-checked={t.on}
                      aria-label={t.title}
                      className={`dash-switch ${t.on ? "dash-switch--on" : ""}`}
                      disabled={t.disabled}
                    >
                      <span />
                    </button>
                  </div>
                ))}
              </div>
            </section>

            <div className="dash-side-col">
              <section className="dash-card dash-metrics">
                <div className="dash-metrics-head">
                  <div>
                    <span className="dash-label dash-label--orange">LOCAL CHECKPOINT</span>
                    <h2 className="dash-h2">Whisper Model Status</h2>
                  </div>
                  <span className="dash-badge">{config?.model.device ?? "cpu"} / {config?.model.compute_type ?? "int8"}</span>
                </div>
                <div className="dash-metric-boxes">
                  <div className="dash-metric">
                    <b className="dash-blue">{stats?.dialect_count ?? 0}</b>
                    <span>DIALECTS</span>
                  </div>
                  <div className="dash-metric">
                    <b className="dash-orange">{stats?.recordings_count ?? 0}</b>
                    <span>RECORDINGS</span>
                  </div>
                  <div className="dash-metric">
                    <b className="dash-orange">{stats?.average_processing_seconds != null ? `${stats.average_processing_seconds.toFixed(1)}s` : "—"}</b>
                    <span>AVG PROCESSING</span>
                  </div>
                </div>
                <div className="dash-profile-head">
                  <span className="dash-mono-sm">Model</span>
                  <span className="dash-mono-sm">{config?.model.name ?? "—"}</span>
                </div>
                <div className="dash-progress">
                  <span style={{ width: stats && stats.recordings_count > 0 ? "100%" : "8%" }} />
                </div>
              </section>

              <section className="dash-card dash-storage">
                <div className="dash-storage-head">
                  <div>
                    <strong>Local Storage &amp; Cache</strong>
                    <span>Backend-stored audio corpus</span>
                  </div>
                </div>
                <div className="dash-storage-body">
                  <div>
                    <b>{stats ? formatHours(stats.total_duration_seconds) : "—"}</b>
                    <span>Audio Stored</span>
                  </div>
                  <div className="dash-storage-right">
                    <b>{stats ? formatBytes(stats.total_size_bytes) : "—"}</b>
                    <span>{config?.model.compute_type?.toUpperCase() ?? ""}</span>
                  </div>
                </div>
              </section>
            </div>
          </div>

          <section className="dash-recent">
            <span className="dash-label dash-label--orange">CORPUS ARCHIVE</span>
            <div className="dash-recent-head">
              <h2 className="dash-title dash-title--md">Recent Recordings &amp; Transcriptions</h2>
              <div className="dash-chips">
                {categories.map((f) => (
                  <button
                    key={f.key}
                    type="button"
                    className={`dash-chip dash-chip--sm ${filter === f.key ? "dash-chip--active" : ""}`}
                    onClick={() => setFilter(f.key)}
                  >
                    {f.key === "All" ? `All (${f.count})` : `${f.label} (${f.count})`}
                  </button>
                ))}
              </div>
            </div>

            <div className="dash-list">
              {isLoading && <p className="dash-empty">Loading recordings…</p>}
              {error && <p className="dash-empty">Could not load recordings.</p>}
              {!isLoading && !error && recordings.map((r) => (
                <article key={r.id} className="dash-row">
                  <div className="dash-row-icon">🎙</div>
                  <div className="dash-row-body">
                    <div className="dash-row-title">
                      <h3>{r.title}</h3>
                      {r.dialect && <span className="dash-badge dash-badge--sm">{r.dialect}</span>}
                      <span className="dash-badge dash-badge--sm">{formatDurationLabel(r.duration_seconds)}</span>
                      {r.language && <span className="dash-acc">{r.language.toUpperCase()}</span>}
                    </div>
                    <p>{r.excerpt || "No transcript yet."}</p>
                  </div>
                  <div className="dash-row-actions">
                    <button type="button" className="dash-ghost-btn" onClick={() => navigate(`/history?id=${encodeURIComponent(r.id)}`)}>View Transcript</button>
                  </div>
                </article>
              ))}
              {!isLoading && !error && recordings.length === 0 && <p className="dash-empty">No recordings yet. Upload audio to create one.</p>}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
