"""Track completed and planned lessons separately from dated sessions."""
from alembic import op
import sqlalchemy as sa
revision = "0002_lesson_counts"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("courses", sa.Column("completed_lessons", sa.Integer(), nullable=True))
    op.add_column("courses", sa.Column("total_lessons", sa.Integer(), nullable=True))

def downgrade():
    op.drop_column("courses", "total_lessons")
    op.drop_column("courses", "completed_lessons")
