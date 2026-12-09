import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import Aside from "./../../components/Aside/Aside";
import Header from "./../../components/Header/Header";
import { useConfig, useRecording, useRecordings, useStats } from "../../api/queries";
import { apiUrl } from "../../api/client";
import { useUpload } from "../../components/Upload/UploadProvider";
import { formatBytes, formatDuration, formatDurationLabel, formatHours, formatWhen } from "../../lib/format";
import "./History.css";

const speeds = ["0.75x", "1.0x", "1.25x", "1.5x"];

export default function History() {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedId = searchParams.get("id");
  const [filter, setFilter] = useState("All");
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [sort, setSort] = useState<"newest" | "oldest">("newest");
  const [speed, setSpeed] = useState("1.0x");
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [playing, setPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const { openUpload } = useUpload();
  const { data: config } = useConfig();
  const { data: stats } = useStats();

  useEffect(() => {
    const t = setTimeout(() => setDebouncedQuery(query), 250);
    return () => clearTimeout(t);
  }, [query]);

  const { data: list, isLoading, error } = useRecordings({ search: debouncedQuery, category: filter, sort, limit: 50, offset: 0 });
  const items = useMemo(() => list?.items ?? [], [list]);
  const categories = list?.categories ?? [{ key: "All", label: "All", count: 0 }];

  useEffect(() => {
    if (!selectedId && items.length > 0) {
      setSearchParams({ id: items[0].id }, { replace: true });
    }
  }, [items, selectedId, setSearchParams]);

  const detailId = selectedId ?? items[0]?.id ?? null;
  const { data: selected, isLoading: detailLoading } = useRecording(detailId);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;
    audio.playbackRate = Number(speed.replace("x", ""));
  }, [speed, selected?.id]);

  const togglePlay = async () => {
    const audio = audioRef.current;
    if (!audio || !selected?.has_audio) return;
    if (playing) {
      audio.pause();
    } else {
      await audio.play();
    }
  };

  const seekBy = (delta: number) => {
    const audio = audioRef.current;
    if (!audio) return;
    audio.currentTime = Math.max(0, Math.min(audio.duration || effectiveDuration || 0, audio.currentTime + delta));
  };

  const effectiveDuration = duration || selected?.duration_seconds || 0;
  const progress = effectiveDuration > 0 ? Math.min(1, currentTime / effectiveDuration) : 0;
  const waveform = useMemo(() => {
    if (selected?.waveform && selected.waveform.length > 0) return selected.waveform;
    return Array.from({ length: 90 }, (_, i) => Math.round(18 + Math.abs(Math.sin(i * 0.9) * 26 + Math.sin(i * 0.31) * 18)));
  }, [selected]);

  return (
    <div className="hist">
      <Aside />

      <div className="hist-main">
        <Header />

        <div className="hist-content">
          <div className="hist-top">
            <div>
              <span className="hist-label hist-label--orange">CORPUS ARCHIVE • BACKEND SYNCED</span>
              <h1 className="hist-title">Audio &amp; Transcripts History</h1>
            </div>
            <div className="hist-tools">
              <button
                type="button"
                className="hist-btn hist-btn--select"
                onClick={() => setSort((s) => (s === "newest" ? "oldest" : "newest"))}
              >
                Sort: {sort === "newest" ? "Newest First" : "Oldest First"} ⌄
              </button>
              <button type="button" className="hist-btn" onClick={openUpload}>⇪ Upload Audio File</button>
            </div>
          </div>

          <div className="hist-search-bar">
            <div className="hist-search">
              <span>⌕</span>
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search in recordings, transcripts, or dialect..."
              />
              <span className="hist-mic">🎙</span>
            </div>
            <div className="hist-filters">
              {categories.map((f) => (
                <button
                  key={f.key}
                  type="button"
                  className={`hist-chip ${filter === f.key ? "hist-chip--active" : ""}`}
                  onClick={() => setFilter(f.key)}
                >
                  {f.label} ({f.count})
                </button>
              ))}
            </div>
          </div>

          <div className="hist-cols">
            <div className="hist-left">
              <div className="hist-left-head">
                <h2>
                  <span className="hist-dot" /> {list?.total ?? 0} Audio Files Stored
                </h2>
                <span className="hist-badge">Dialects: {stats?.dialect_count ?? 0}</span>
              </div>

              {isLoading && <p className="hist-empty">Loading recordings…</p>}
              {error && <p className="hist-empty">Could not load recordings.</p>}
              {!isLoading && !error && items.map((r) => {
                const active = r.id === detailId;
                return (
                  <button
                    key={r.id}
                    type="button"
                    className={`hist-item ${active ? "hist-item--active" : ""}`}
                    onClick={() => { setPlaying(false); setCurrentTime(0); setDuration(0); setSearchParams({ id: r.id }); }}
                  >
                    <div className="hist-item-meta">
                      {active ? (
                        <span className="hist-tag-orange">ACTIVE</span>
                      ) : (
                        <span className="hist-tag-dim">{r.category}</span>
                      )}
                      <span className="hist-when">{formatWhen(r.created_at)}</span>
                      <span className="hist-dur">◷ {formatDurationLabel(r.duration_seconds)}</span>
                    </div>
                    <h3>{r.title}</h3>
                    <p>{r.excerpt || "No transcript available."}</p>
                    <div className="hist-item-foot">
                      {r.dialect && <span className="hist-badge">{r.dialect}</span>}
                      {r.language && <span className="hist-badge hist-badge--acc">{r.language.toUpperCase()}</span>}
                      <span className="hist-badge hist-badge--dim">{r.audio_format.toUpperCase()}</span>
                    </div>
                  </button>
                );
              })}
              {!isLoading && !error && items.length === 0 && <p className="hist-empty">No recordings found.</p>}

              <div className="hist-storage">
                <div>
                  <strong>{stats ? formatHours(stats.total_duration_seconds) : "—"} Audio Stored</strong>
                  <span>{stats ? formatBytes(stats.total_size_bytes) : "—"} • Backend storage</span>
                </div>
              </div>
            </div>

            <div className="hist-right">
              <section className="hist-card hist-player">
                {detailLoading && <p className="hist-empty">Loading recording…</p>}
                {!detailLoading && !selected && <p className="hist-empty">Select a recording.</p>}
                {selected && (
                  <>
                    <div className="hist-player-top">
                      <div>
                        <div className="hist-tag-row">
                          <span className="hist-tag-orange">{selected.has_audio ? "AUDIO AVAILABLE" : "METADATA ONLY"}</span>
                          <span className="hist-label">ID: {selected.id}</span>
                        </div>
                        <h2 className="hist-h2">{selected.title}</h2>
                        <p className="hist-sub">
                          {selected.dialect ?? "Unspecified dialect"} • {formatWhen(selected.created_at)}
                        </p>
                        <p className="hist-sub hist-sub--strong">{selected.audio_format.toUpperCase()} • {formatBytes(selected.size_bytes)}</p>
                      </div>
                      <div className="hist-acc-box">
                        <b>{selected.language ? selected.language.toUpperCase() : "—"}</b>
                        <span>{config?.model.name ?? "whisper"} / {config?.model.compute_type ?? ""}</span>
                      </div>
                    </div>

                    <div className="hist-wave" aria-hidden="true">
                      {waveform.map((h, i) => {
                        const done = i / waveform.length <= progress;
                        return (
                          <span
                            key={i}
                            className={done ? "hist-wave-bar hist-wave-bar--done" : "hist-wave-bar"}
                            style={{ height: `${Math.max(8, h)}%` }}
                          />
                        );
                      })}
                      <span className="hist-playhead" style={{ left: `${progress * 100}%` }}>
                        <em>{formatDuration(currentTime)}</em>
                      </span>
                    </div>

                    {selected.has_audio ? (
                      <audio
                        key={selected.id}
                        ref={audioRef}
                        src={apiUrl(`/recordings/${selected.id}/audio`)}
                        preload="metadata"
                        onPlay={() => setPlaying(true)}
                        onPause={() => setPlaying(false)}
                        onLoadedMetadata={(e) => {
                          setDuration(e.currentTarget.duration || selected.duration_seconds);
                          setCurrentTime(0);
                        }}
                        onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
                        onEnded={() => { setPlaying(false); setCurrentTime(0); }}
                      />
                    ) : (
                      <p className="hist-empty">Audio file not available for this seeded record.</p>
                    )}

                    <div className="hist-controls">
                      <button
                        type="button"
                        className="hist-play"
                        onClick={togglePlay}
                        aria-label={playing ? "Pause" : "Play"}
                        disabled={!selected.has_audio}
                      >
                        {playing ? "❚❚" : "▶"}
                      </button>
                      <button type="button" className="hist-round" aria-label="Back 10 seconds" onClick={() => seekBy(-10)} disabled={!selected.has_audio}>↺</button>
                      <button type="button" className="hist-round" aria-label="Forward 10 seconds" onClick={() => seekBy(10)} disabled={!selected.has_audio}>↻</button>
                      <span className="hist-time">
                        <b>{formatDuration(currentTime)}</b> / {formatDuration(effectiveDuration)} min
                      </span>
                    </div>

                    <div className="hist-speed-row">
                      <div className="hist-speeds">
                        {speeds.map((s) => (
                          <button
                            key={s}
                            type="button"
                            className={`hist-speed ${speed === s ? "hist-speed--active" : ""}`}
                            onClick={() => setSpeed(s)}
                          >
                            {s}
                          </button>
                        ))}
                      </div>
                    </div>
                  </>
                )}
              </section>

              {selected && (
                <section className="hist-card hist-transcript">
                  <div className="hist-transcript-head">
                    <h2 className="hist-h2">
                      <span className="hist-bars-icon">▮▮</span> TRANSCRIPT
                    </h2>
                    <div className="hist-transcript-actions">
                      <a className="hist-btn" href={apiUrl(`/recordings/${selected.id}/export?format=txt`)}>Download TXT</a>
                      <a className="hist-btn" href={apiUrl(`/recordings/${selected.id}/export?format=srt`)}>Download SRT</a>
                      <a className="hist-btn" href={apiUrl(`/recordings/${selected.id}/export?format=json`)}>JSON</a>
                    </div>
                  </div>

                  <div className="hist-verbatim">
                    <div className="hist-verbatim-head">
                      <span>● TRANSCRIPT ({selected.language?.toUpperCase() ?? "AUTO"})</span>
                      <span>{selected.segment_count} segments</span>
                    </div>
                    <p>{selected.transcript_text || "No transcript available."}</p>
                  </div>

                  {selected.translation_text && (
                    <div className="hist-translation">
                      <div className="hist-verbatim-head">
                        <span>⇄ ENGLISH TRANSLATION</span>
                        <span className="hist-orange">Whisper translate</span>
                      </div>
                      <p>{selected.translation_text}</p>
                    </div>
                  )}

                  <div className="hist-seg-head">
                    <span>TIMESTAMP SEGMENTS</span>
                    <span>{selected.segments.length} Detected</span>
                  </div>
                  <div className="hist-segments">
                    {selected.segments.map((s) => (
                      <div key={s.index} className="hist-seg">
                        <span className="hist-seg-range">{formatDuration(s.start_seconds)} - {formatDuration(s.end_seconds)}</span>
                        <span className="hist-seg-info">
                          <strong>{s.text}</strong>
                          {s.speaker && <em>{s.speaker}</em>}
                        </span>
                        <span className="hist-seg-acc">{selected.language?.toUpperCase() ?? ""}</span>
                      </div>
                    ))}
                    {selected.segments.length === 0 && <p className="hist-empty">No segments available.</p>}
                  </div>
                </section>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
