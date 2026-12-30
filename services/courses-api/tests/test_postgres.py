"""Integration test against a disposable schema in a PostgreSQL test database."""
import os
import uuid
from pathlib import Path
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from app.database import get_db
from app.main import app

@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="TEST_DATABASE_URL absent")
def test_postgres_migrations_and_persistence(monkeypatch, tmp_path):
    url = os.environ["TEST_DATABASE_URL"]
    schema = "test_" + uuid.uuid4().hex
    admin = create_engine(url)
    with admin.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    scoped_url = make_url(url).update_query_dict({"options": f"-csearch_path={schema}"})
    scoped = create_engine(scoped_url)
    try:
        from app import main
        monkeypatch.setattr(main, "UPLOAD_DIR", tmp_path)
        monkeypatch.setenv("DATABASE_URL", scoped_url.render_as_string(hide_password=False))
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
        command.upgrade(config, "head")
        factory = sessionmaker(bind=scoped)
        def db_override():
            with factory() as db:
                yield db
        app.dependency_overrides[get_db] = db_override
        with TestClient(app) as client:
            course = client.post("/api/courses", json={"title": "Intégration"}).json()
            course_id = course["id"]
            assert client.post(f"/api/courses/{course_id}/sessions", json={"session_date": "2026-11-22T10:00:00Z", "duration_minutes": 45, "subject": "TP"}).status_code == 201
            assert client.post(f"/api/courses/{course_id}/documents", files={"file": ("support.pdf", b"%PDF-1.4\n", "application/pdf")}).status_code == 201
        scoped.dispose()
        with TestClient(app) as client:
            saved = client.get(f"/api/courses/{course_id}").json()
            assert saved["sessions"][0]["duration_minutes"] == 45
            assert client.get(saved["documents"][0]["preview_url"]).status_code == 200
            assert client.delete(f"/api/courses/{course_id}").status_code == 204
    finally:
        app.dependency_overrides.pop(get_db, None)
        scoped.dispose()
        with admin.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()
