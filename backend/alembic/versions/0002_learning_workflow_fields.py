"""add workflow fields for schedules, assignments, and tests"""
from alembic import op
import sqlalchemy as sa

revision = "0002_learning_workflow_fields"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("schedules", sa.Column("session_type", sa.String(length=40), nullable=False, server_default="live_class"))
    op.add_column("schedules", sa.Column("agenda", sa.Text(), nullable=True))
    op.add_column("schedules", sa.Column("resource_link", sa.String(length=500), nullable=True))
    op.add_column("assignments", sa.Column("google_form_url", sa.String(length=500), nullable=True))
    op.add_column("assignments", sa.Column("start_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("assignments", sa.Column("end_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tests", sa.Column("google_form_url", sa.String(length=500), nullable=True))
    op.add_column("tests", sa.Column("meeting_link", sa.String(length=500), nullable=True))
    op.add_column("tests", sa.Column("start_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tests", sa.Column("end_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    for table, columns in {"tests": ["end_at", "start_at", "meeting_link", "google_form_url"], "assignments": ["end_at", "start_at", "google_form_url"], "schedules": ["resource_link", "agenda", "session_type"]}.items():
        for column in columns:
            op.drop_column(table, column)
