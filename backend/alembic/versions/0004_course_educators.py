"""allow multiple scoped educators per course"""
from alembic import op
import sqlalchemy as sa

revision = "0004_course_educators"
down_revision = "0003_assignment_links"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "course_educators",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("course_id", sa.UUID(), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("educator_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.UniqueConstraint("course_id", "educator_id", name="uq_course_educator"),
    )
    op.create_index("ix_course_educators_course_id", "course_educators", ["course_id"])
    op.create_index("ix_course_educators_educator_id", "course_educators", ["educator_id"])


def downgrade() -> None:
    op.drop_table("course_educators")
