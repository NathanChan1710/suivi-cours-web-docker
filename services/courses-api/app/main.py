import os
import logging
import uuid
from pathlib import Path
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from .database import get_db
from .models import Course, CourseSession, Document
from .schemas import CourseInput, CourseOut, CourseUpdate, SessionInput, SessionOut, SessionUpdate, DocumentOut, validate_lesson_counts

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads"))
MAX_PDF_BYTES = 20 * 1024 * 1024
logger = logging.getLogger(__name__)
app = FastAPI(title="Courses API", version="1.0.0", description="Gestion des cours, séances et PDF associés.")

def remove_file(stored_name: str):
    try:
        (UPLOAD_DIR / stored_name).unlink(missing_ok=True)
    except OSError:
        logger.exception("Impossible de supprimer un fichier de cours")

def course_query():
    return select(Course).options(selectinload(Course.sessions), selectinload(Course.documents))

def attach_document_urls(course: Course):
    for doc in course.documents:
        doc.preview_url = f"/api/courses/{course.id}/documents/{doc.id}/preview"
    return course

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/courses", response_model=list[CourseOut])
def list_courses(db: Session = Depends(get_db)):
    items = db.scalars(course_query().order_by(Course.title)).all()
    return [attach_document_urls(c) for c in items]

@app.post("/api/courses", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseInput, db: Session = Depends(get_db)):
    course = Course(**payload.model_dump())
    db.add(course)
    db.commit()
    return attach_document_urls(db.scalar(course_query().where(Course.id == course.id)))

@app.get("/api/courses/{course_id}", response_model=CourseOut)
def get_course(course_id: int, db: Session = Depends(get_db)):
    course = db.scalar(course_query().where(Course.id == course_id))
    if not course:
        raise HTTPException(404, "Cours introuvable")
    return attach_document_urls(course)

@app.patch("/api/courses/{course_id}", response_model=CourseOut)
def update_course(course_id: int, payload: CourseUpdate, db: Session = Depends(get_db)):
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(404, "Cours introuvable")
    changes = payload.model_dump(exclude_unset=True)
    try:
        validate_lesson_counts(changes.get("completed_lessons", course.completed_lessons), changes.get("total_lessons", course.total_lessons))
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    for key, value in changes.items():
        setattr(course, key, value)
    db.commit()
    return attach_document_urls(db.scalar(course_query().where(Course.id == course_id)))

@app.delete("/api/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int, db: Session = Depends(get_db)):
    course = db.scalar(course_query().where(Course.id == course_id))
    if not course:
        raise HTTPException(404, "Cours introuvable")
    names = [document.stored_name for document in course.documents]
    db.delete(course)
    db.commit()
    for name in names:
        remove_file(name)

@app.post("/api/courses/{course_id}/sessions", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
def create_session(course_id: int, payload: SessionInput, db: Session = Depends(get_db)):
    if not db.get(Course, course_id):
        raise HTTPException(404, "Cours introuvable")
    item = CourseSession(course_id=course_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

@app.patch("/api/courses/{course_id}/sessions/{session_id}", response_model=SessionOut)
def update_session(course_id: int, session_id: int, payload: SessionUpdate, db: Session = Depends(get_db)):
    item = db.scalar(select(CourseSession).where(CourseSession.id == session_id, CourseSession.course_id == course_id))
    if not item:
        raise HTTPException(404, "Séance introuvable")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item

@app.delete("/api/courses/{course_id}/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(course_id: int, session_id: int, db: Session = Depends(get_db)):
    item = db.scalar(select(CourseSession).where(CourseSession.id == session_id, CourseSession.course_id == course_id))
    if not item:
        raise HTTPException(404, "Séance introuvable")
    db.delete(item)
    db.commit()

@app.get("/api/courses/{course_id}/documents", response_model=list[DocumentOut])
def list_documents(course_id: int, db: Session = Depends(get_db)):
    if not db.get(Course, course_id):
        raise HTTPException(404, "Cours introuvable")
    docs = db.scalars(select(Document).where(Document.course_id == course_id).order_by(Document.created_at.desc())).all()
    return [DocumentOut(id=d.id, filename=d.filename, created_at=d.created_at, preview_url=f"/api/courses/{course_id}/documents/{d.id}/preview") for d in docs]

@app.post("/api/courses/{course_id}/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def upload_document(course_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not db.get(Course, course_id):
        raise HTTPException(404, "Cours introuvable")
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf" or file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(415, "Seuls les fichiers PDF sont acceptés")
    stored_name = f"{uuid.uuid4()}.pdf"
    destination = UPLOAD_DIR / stored_name
    size = 0
    try:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        with destination.open("wb") as out:
            while chunk := file.file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_PDF_BYTES:
                    raise HTTPException(413, "Le PDF dépasse 20 Mo")
                if size == len(chunk) and not chunk.startswith(b"%PDF-"):
                    raise HTTPException(415, "Le fichier n'est pas un PDF valide")
                out.write(chunk)
        if size == 0:
            raise HTTPException(415, "Le fichier PDF est vide")
    except Exception:
        remove_file(stored_name)
        raise
    item = Document(id=str(uuid.uuid4()), course_id=course_id, filename=Path(file.filename).name[:255], stored_name=stored_name)
    try:
        db.add(item)
        db.commit()
    except Exception:
        db.rollback()
        remove_file(stored_name)
        raise
    db.refresh(item)
    return DocumentOut(id=item.id, filename=item.filename, created_at=item.created_at, preview_url=f"/api/courses/{course_id}/documents/{item.id}/preview")

@app.get("/api/courses/{course_id}/documents/{document_id}/preview")
def preview_document(course_id: int, document_id: str, db: Session = Depends(get_db)):
    item = db.scalar(select(Document).where(Document.id == document_id, Document.course_id == course_id))
    if not item:
        raise HTTPException(404, "Document introuvable")
    path = UPLOAD_DIR / item.stored_name
    if not path.is_file():
        raise HTTPException(404, "Fichier manquant")
    return FileResponse(path, media_type="application/pdf", filename=item.filename, content_disposition_type="inline")

@app.delete("/api/courses/{course_id}/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(course_id: int, document_id: str, db: Session = Depends(get_db)):
    item = db.scalar(select(Document).where(Document.id == document_id, Document.course_id == course_id))
    if not item:
        raise HTTPException(404, "Document introuvable")
    stored_name = item.stored_name
    db.delete(item)
    db.commit()
    remove_file(stored_name)
