from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator
class SessionInput(BaseModel):
    session_date: datetime
    duration_minutes: int = Field(gt=0, le=1440)
    subject: str = Field(min_length=1, max_length=160)
    notes: str | None = None
class SessionUpdate(BaseModel):
    session_date: datetime | None = None
    duration_minutes: int | None = Field(default=None, gt=0, le=1440)
    subject: str | None = Field(default=None, min_length=1, max_length=160)
    notes: str | None = None
    @model_validator(mode="after")
    def reject_null_required_fields(self):
        for field in ("session_date", "duration_minutes", "subject"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} ne peut pas être null")
        return self
class SessionOut(SessionInput):
    id: int
    course_id: int
    model_config = ConfigDict(from_attributes=True)
def validate_lesson_counts(completed, total):
    if (completed is None) != (total is None):
        raise ValueError("Renseignez les deux nombres de cours")
    if completed is not None and completed > total:
        raise ValueError("Le nombre de cours complétés dépasse le total")

class CourseInput(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    code: str | None = Field(default=None, max_length=40)
    description: str | None = None
    completed_lessons: int | None = Field(default=None, ge=0)
    total_lessons: int | None = Field(default=None, ge=0)
    @model_validator(mode="after")
    def check_counts(self):
        validate_lesson_counts(self.completed_lessons, self.total_lessons)
        return self
class CourseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    code: str | None = Field(default=None, max_length=40)
    description: str | None = None
    completed_lessons: int | None = Field(default=None, ge=0)
    total_lessons: int | None = Field(default=None, ge=0)
    @model_validator(mode="after")
    def reject_null_title(self):
        if "title" in self.model_fields_set and self.title is None:
            raise ValueError("title ne peut pas être null")
        return self
class DocumentOut(BaseModel):
    id: str
    filename: str
    created_at: datetime
    preview_url: str
    model_config = ConfigDict(from_attributes=True)
class CourseOut(CourseInput):
    id: int
    created_at: datetime
    sessions: list[SessionOut] = []
    documents: list[DocumentOut] = []
    model_config = ConfigDict(from_attributes=True)
