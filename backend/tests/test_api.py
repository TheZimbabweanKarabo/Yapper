from io import BytesIO

from app.transcription import SegmentResult, Transcription


def fake_transcription(text="Dumelang lefatshe", task="transcribe"):
    return Transcription(
        text=text if task == "transcribe" else "Hello world",
        detected_language="tn",
        language_probability=0.99,
        duration_seconds=12.5,
        segments=[SegmentResult(index=0, start_seconds=0.0, end_seconds=12.5, text=text if task == "transcribe" else "Hello world")],
    )


def test_health_and_config(client):
    c, _, _ = client
    r = c.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

    r = c.get("/api/v1/config")
    assert r.status_code == 200
    data = r.json()
    assert data["app"]["name"] == "Yapper"
    assert data["features"]["translation"] is True
    assert data["features"]["diarization"] is False


def test_seeded_list_and_detail(client):
    c, _, _ = client
    r = c.get("/api/v1/recordings")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 4
    assert len(data["items"]) == 4
    assert any(cat["key"] == "All" and cat["count"] == 4 for cat in data["categories"])

    rec_id = data["items"][0]["id"]
    r = c.get(f"/api/v1/recordings/{rec_id}")
    assert r.status_code == 200
    detail = r.json()
    assert detail["id"] == rec_id
    assert "transcript_text" in detail
    assert isinstance(detail["segments"], list)


def test_search_and_category_filter(client):
    c, _, _ = client
    r = c.get("/api/v1/recordings", params={"category": "Kgotla"})
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 2
    assert all(item["category"] == "Kgotla" for item in data["items"])

    r = c.get("/api/v1/recordings", params={"search": "Botsogo"})
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 1
    assert data["items"][0]["title"].startswith("Seromamowa")


def test_transcribe_persists_and_delete(client, monkeypatch):
    c, main, transcription = client

    def fake(path, language=None, task="transcribe"):
        return fake_transcription(task=task)

    monkeypatch.setattr(main, "transcribe_file", fake)
    monkeypatch.setattr(main, "dumps_waveform", lambda _p: "[1,2,3]")

    files = {"file": ("sample.wav", BytesIO(b"fake audio bytes"), "audio/wav")}
    form = {"title": "Test upload", "category": "Uploads", "dialect": "Sekgatla", "translate": "true"}
    r = c.post("/api/v1/transcribe", files=files, data=form)
    assert r.status_code == 201
    detail = r.json()
    assert detail["title"] == "Test upload"
    assert detail["has_audio"] is True
    assert detail["translation_text"] == "Hello world"
    assert detail["waveform"] == [1.0, 2.0, 3.0]

    r = c.get("/api/v1/stats")
    assert r.status_code == 200
    assert r.json()["recordings_count"] == 5

    rec_id = detail["id"]
    r = c.get(f"/api/v1/recordings/{rec_id}/audio")
    assert r.status_code == 200

    r = c.delete(f"/api/v1/recordings/{rec_id}")
    assert r.status_code == 200
    r = c.get(f"/api/v1/recordings/{rec_id}")
    assert r.status_code == 404
