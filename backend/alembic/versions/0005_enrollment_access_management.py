"""enrollment access management + student suspend reason

Revision ID: 0005_enrollment_access
Revises: 0004_course_educators
Create Date: 2026-06-05
"""

from alembic import op
import sqlalchemy as sa

revision = "0005_enrollment_access"
down_revision = "0004_course_educators"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("suspended_reason", sa.Text(), nullable=True))

    op.add_column("enrollments", sa.Column("fee_scheme_id", sa.UUID(), sa.ForeignKey("fee_schemes.id"), nullable=True))
    op.add_column("enrollments", sa.Column("blocked_reason", sa.Text(), nullable=True))
    op.add_column("enrollments", sa.Column("blocked_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_enrollments_fee_scheme_id", "enrollments", ["fee_scheme_id"])


def downgrade() -> None:
    op.drop_index("ix_enrollments_fee_scheme_id", table_name="enrollments")
    op.drop_column("enrollments", "blocked_at")
    op.drop_column("enrollments", "blocked_reason")
    op.drop_column("enrollments", "fee_scheme_id")
    op.drop_column("users", "suspended_reason")
