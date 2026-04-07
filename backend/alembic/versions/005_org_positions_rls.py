"""enable RLS on org_positions and org_collaborations

Revision ID: 005
Revises: 004
Create Date: 2026-04-07

"""
from typing import Sequence, Union

from alembic import op

from app.db.rls import rls_enable_table

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(rls_enable_table("org_positions"))
    op.execute(rls_enable_table("org_collaborations"))


def downgrade() -> None:
    for t in ("org_collaborations", "org_positions"):
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_select ON {t};")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_insert ON {t};")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_update ON {t};")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_delete ON {t};")
        op.execute(f"ALTER TABLE {t} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {t} DISABLE ROW LEVEL SECURITY;")
