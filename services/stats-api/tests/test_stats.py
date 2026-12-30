import pytest
import httpx
from fastapi.testclient import TestClient
from app import main

class Response:
    def raise_for_status(self):
        return None
    def json(self):
        return [
            {"id": 1, "title": "Réseaux", "sessions": [{"duration_minutes": 60}, {"duration_minutes": 90}]},
            {"id": 2, "title": "Maths", "sessions": [{"duration_minutes": 45}]},
        ]

class FakeClient:
    async def __aenter__(self): return self
    async def __aexit__(self, *args): return None
    async def get(self, url):
        assert url.endswith("/api/courses")
        return Response()

def test_stats_aggregate_from_courses_api(monkeypatch):
    monkeypatch.setattr(main.httpx, "AsyncClient", lambda **kwargs: FakeClient())
    result = TestClient(main.app).get("/api/stats")
    assert result.status_code == 200
    assert result.json() == {"total_courses": 2, "total_sessions": 3, "total_minutes": 195, "courses": [
        {"course_id": 1, "title": "Réseaux", "session_count": 2, "total_minutes": 150},
        {"course_id": 2, "title": "Maths", "session_count": 1, "total_minutes": 45},
    ]}

def test_empty_courses(monkeypatch):
    monkeypatch.setattr(Response, "json", lambda self: [])
    monkeypatch.setattr(main.httpx, "AsyncClient", lambda **kwargs: FakeClient())
    assert TestClient(main.app).get("/api/stats").json() == {"total_courses": 0, "total_sessions": 0, "total_minutes": 0, "courses": []}

def test_course_without_sessions(monkeypatch):
    monkeypatch.setattr(Response, "json", lambda self: [{"id": 1, "title": "Cours", "sessions": []}])
    monkeypatch.setattr(main.httpx, "AsyncClient", lambda **kwargs: FakeClient())
    result = TestClient(main.app).get("/api/stats").json()
    assert result["total_minutes"] == 0 and result["courses"][0]["session_count"] == 0

def test_upstream_unavailable(monkeypatch):
    async def fail(self, url):
        raise httpx.ConnectError("unavailable")
    monkeypatch.setattr(FakeClient, "get", fail)
    monkeypatch.setattr(main.httpx, "AsyncClient", lambda **kwargs: FakeClient())
    assert TestClient(main.app).get("/api/stats").status_code == 502
