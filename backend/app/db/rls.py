from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def set_tenant_context(session: AsyncSession, tenant_id: str, user_id: str) -> None:
    """Set session vars used by RLS policies (PostgreSQL custom GUC via set_config)."""
    await session.execute(text("SELECT set_config('worksim.tenant_id', :tid, true)"), {"tid": tenant_id})
    await session.execute(text("SELECT set_config('worksim.user_id', :uid, true)"), {"uid": user_id})


def rls_enable_table(table: str) -> str:
    """Return SQL to enable RLS and tenant isolation policies for a tenant-scoped table."""
    tid = "NULLIF(current_setting('worksim.tenant_id', true), '')::uuid"
    return f"""
    ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
    ALTER TABLE {table} FORCE ROW LEVEL SECURITY;
    DROP POLICY IF EXISTS tenant_isolation_select ON {table};
    DROP POLICY IF EXISTS tenant_isolation_insert ON {table};
    DROP POLICY IF EXISTS tenant_isolation_update ON {table};
    DROP POLICY IF EXISTS tenant_isolation_delete ON {table};
    CREATE POLICY tenant_isolation_select ON {table}
      FOR SELECT USING (tenant_id = {tid});
    CREATE POLICY tenant_isolation_insert ON {table}
      FOR INSERT WITH CHECK (tenant_id = {tid});
    CREATE POLICY tenant_isolation_update ON {table}
      FOR UPDATE USING (tenant_id = {tid});
    CREATE POLICY tenant_isolation_delete ON {table}
      FOR DELETE USING (tenant_id = {tid});
    """
