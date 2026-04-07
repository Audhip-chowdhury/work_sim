"""add grade_level to org_positions

Revision ID: 004
Revises: 003
Create Date: 2026-04-07

"""
from typing import Sequence, Union

from alembic import op

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE org_positions ADD COLUMN IF NOT EXISTS grade_level INTEGER NOT NULL DEFAULT 3;")


def downgrade() -> None:
    op.execute("ALTER TABLE org_positions DROP COLUMN IF EXISTS grade_level;")
