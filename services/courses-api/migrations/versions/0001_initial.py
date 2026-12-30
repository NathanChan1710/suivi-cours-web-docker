"""Create courses, sessions, and document metadata."""
from alembic import op
import sqlalchemy as sa
revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None
def upgrade():
    op.create_table("courses", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("title", sa.String(160), nullable=False), sa.Column("code", sa.String(40)), sa.Column("description", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_courses_title", "courses", ["title"])
    op.create_table("sessions", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("course_id", sa.Integer(), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False), sa.Column("session_date", sa.DateTime(timezone=True), nullable=False), sa.Column("duration_minutes", sa.Integer(), nullable=False), sa.Column("subject", sa.String(160), nullable=False), sa.Column("notes", sa.Text()))
    op.create_index("ix_sessions_course_id", "sessions", ["course_id"])
    op.create_table("documents", sa.Column("id", sa.String(36), primary_key=True), sa.Column("course_id", sa.Integer(), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False), sa.Column("filename", sa.String(255), nullable=False), sa.Column("stored_name", sa.String(80), nullable=False, unique=True), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_documents_course_id", "documents", ["course_id"])
def downgrade():
    op.drop_index("ix_documents_course_id", table_name="documents")
    op.drop_table("documents")
    op.drop_index("ix_sessions_course_id", table_name="sessions")
    op.drop_table("sessions")
    op.drop_index("ix_courses_title", table_name="courses")
    op.drop_table("courses")
