"""allow null updated_at on org tables (matches ORM TimestampMixin)

Revision ID: 006
Revises: 005
Create Date: 2026-04-07

SQLAlchemy sends explicit NULL for updated_at on insert; NOT NULL + DEFAULT
does not apply when NULL is supplied. Other tenant tables use nullable updated_at.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE org_positions ALTER COLUMN updated_at DROP NOT NULL;")
    op.execute("ALTER TABLE org_collaborations ALTER COLUMN updated_at DROP NOT NULL;")


def downgrade() -> None:
    op.execute("UPDATE org_positions SET updated_at = now() WHERE updated_at IS NULL;")
    op.execute("UPDATE org_collaborations SET updated_at = now() WHERE updated_at IS NULL;")
    op.execute("ALTER TABLE org_positions ALTER COLUMN updated_at SET NOT NULL;")
    op.execute("ALTER TABLE org_collaborations ALTER COLUMN updated_at SET NOT NULL;")
