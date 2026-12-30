import io
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.main import app

@pytest.fixture
def client(tmp_path, monkeypatch):
    from app import main
    monkeypatch.setattr(main, "UPLOAD_DIR", tmp_path)
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(engine)
    def override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)

def test_course_session_and_cascade(client):
    created = client.post("/api/courses", json={"title": "Réseaux", "code": "NET"})
    assert created.status_code == 201
    course_id = created.json()["id"]
    session = client.post(f"/api/courses/{course_id}/sessions", json={"session_date": "2026-11-22T10:00:00Z", "duration_minutes": 90, "subject": "TCP/IP", "notes": "Révision"})
    assert session.status_code == 201
    session_id = session.json()["id"]
    updated = client.patch(f"/api/courses/{course_id}/sessions/{session_id}", json={"subject": "Routage"})
    assert updated.status_code == 200 and updated.json()["subject"] == "Routage"
    assert client.patch(f"/api/courses/{course_id}", json={"description": "Cours"}).status_code == 200
    assert client.get(f"/api/courses/{course_id}").json()["sessions"][0]["subject"] == "Routage"
    assert client.delete(f"/api/courses/{course_id}").status_code == 204
    assert client.get(f"/api/courses/{course_id}").status_code == 404

def test_pdf_upload_preview_and_delete(client):
    course_id = client.post("/api/courses", json={"title": "Mathématiques"}).json()["id"]
    uploaded = client.post(f"/api/courses/{course_id}/documents", files={"file": ("support.pdf", io.BytesIO(b"%PDF-1.4\ncontenu"), "application/pdf")})
    assert uploaded.status_code == 201
    document = uploaded.json()
    preview = client.get(document["preview_url"])
    assert preview.status_code == 200 and preview.headers["content-type"] == "application/pdf"
    assert client.delete(f"/api/courses/{course_id}/documents/{document['id']}").status_code == 204
    assert client.get(document["preview_url"]).status_code == 404

def test_rejects_non_pdf(client):
    course_id = client.post("/api/courses", json={"title": "Physique"}).json()["id"]
    result = client.post(f"/api/courses/{course_id}/documents", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert result.status_code == 415

def test_rejects_empty_pdf(client):
    course_id = client.post("/api/courses", json={"title": "Physique"}).json()["id"]
    result = client.post(f"/api/courses/{course_id}/documents", files={"file": ("vide.pdf", b"", "application/pdf")})
    assert result.status_code == 415

def test_course_delete_removes_document_file(client, tmp_path):
    course_id = client.post("/api/courses", json={"title": "Chimie"}).json()["id"]
    result = client.post(f"/api/courses/{course_id}/documents", files={"file": ("support.pdf", io.BytesIO(b"%PDF-1.4\ncontenu"), "application/pdf")})
    assert result.status_code == 201
    assert len(list(tmp_path.iterdir())) == 1
    assert client.delete(f"/api/courses/{course_id}").status_code == 204
    assert list(tmp_path.iterdir()) == []

def test_required_patch_fields_reject_null(client):
    course_id = client.post("/api/courses", json={"title": "Analyse"}).json()["id"]
    assert client.patch(f"/api/courses/{course_id}", json={"title": None}).status_code == 422
    session = client.post(f"/api/courses/{course_id}/sessions", json={"session_date": "2026-11-22T10:00:00Z", "duration_minutes": 60, "subject": "Limites"}).json()
    for field in ("session_date", "duration_minutes", "subject"):
        assert client.patch(f"/api/courses/{course_id}/sessions/{session['id']}", json={field: None}).status_code == 422
    assert client.patch(f"/api/courses/{course_id}/sessions/{session['id']}", json={"notes": None}).status_code == 200
    assert client.delete(f"/api/courses/{course_id}/sessions/{session['id']}").status_code == 204

def test_pdf_size_and_missing_file(client, tmp_path, monkeypatch):
    from app import main
    monkeypatch.setattr(main, "MAX_PDF_BYTES", 10)
    course_id = client.post("/api/courses", json={"title": "Cours"}).json()["id"]
    url = f"/api/courses/{course_id}/documents"
    assert client.post(url, files={"file": ("big.pdf", b"%PDF-123456", "application/pdf")}).status_code == 413
    assert list(tmp_path.iterdir()) == []
    doc = client.post(url, files={"file": ("ok.pdf", b"%PDF-1", "application/pdf")}).json()
    assert client.get(url).json()[0]["id"] == doc["id"]
    next(tmp_path.iterdir()).unlink()
    assert client.get(doc["preview_url"]).status_code == 404

def test_upload_cleans_file_on_commit_failure(client, tmp_path, monkeypatch):
    from sqlalchemy.orm import Session
    course_id = client.post("/api/courses", json={"title": "Cours"}).json()["id"]
    def fail_commit(self):
        raise RuntimeError("database failure")
    monkeypatch.setattr(Session, "commit", fail_commit)
    with pytest.raises(RuntimeError, match="database failure"):
        client.post(f"/api/courses/{course_id}/documents", files={"file": ("ok.pdf", b"%PDF-1", "application/pdf")})
    assert list(tmp_path.iterdir()) == []

def test_lesson_counts(client):
    created = client.post("/api/courses", json={"title": "Progression", "completed_lessons": 6, "total_lessons": 20})
    assert created.status_code == 201
    course = created.json()
    assert (course["completed_lessons"], course["total_lessons"]) == (6, 20)
    url = f"/api/courses/{course['id']}"
    assert client.patch(url, json={"completed_lessons": 21}).status_code == 422
    assert client.patch(url, json={"completed_lessons": 7}).json()["completed_lessons"] == 7
    assert client.post("/api/courses", json={"title": "Invalide", "completed_lessons": 2, "total_lessons": 1}).status_code == 422
    assert client.post("/api/courses", json={"title": "Incomplet", "completed_lessons": 2}).status_code == 422
