"""split assignment and submission links"""
from alembic import op
import sqlalchemy as sa

revision = "0003_assignment_links"
down_revision = "0002_learning_workflow_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assignments", sa.Column("assignment_link", sa.String(length=500), nullable=True))
    op.add_column("assignments", sa.Column("submission_link", sa.String(length=500), nullable=True))


def downgrade() -> None:
    op.drop_column("assignments", "submission_link")
    op.drop_column("assignments", "assignment_link")
