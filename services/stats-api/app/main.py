import os
import httpx
from fastapi import FastAPI, HTTPException

COURSES_API_URL = os.getenv("COURSES_API_URL", "http://courses-api:8000").rstrip("/")
app = FastAPI(title="Stats API", version="1.0.0", description="Agrégats calculés depuis Courses API.")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/stats")
async def get_stats():
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{COURSES_API_URL}/api/courses")
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(502, "L'API des cours est momentanément indisponible") from exc
    courses = response.json()
    items = []
    total_minutes = 0
    total_sessions = 0
    for course in courses:
        sessions = course.get("sessions", [])
        minutes = sum(int(session.get("duration_minutes", 0)) for session in sessions)
        count = len(sessions)
        total_minutes += minutes
        total_sessions += count
        items.append({"course_id": course["id"], "title": course["title"], "session_count": count, "total_minutes": minutes})
    return {"total_courses": len(courses), "total_sessions": total_sessions, "total_minutes": total_minutes, "courses": items}
