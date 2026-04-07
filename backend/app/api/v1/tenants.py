from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.api.deps import DbSession, UserDb, require_roles
from app.models import Tenant, TenantMembership

router = APIRouter(prefix="/tenants", tags=["tenants"])


class TenantCreate(BaseModel):
    name: str
    industry: str | None = None
    config_json: dict[str, Any] = Field(default_factory=dict)


class TenantUpdate(BaseModel):
    name: str | None = None
    logo_url: str | None = None
    industry: str | None = None
    config_json: dict[str, Any] | None = None


@router.get("/mine")
async def list_my_tenants(request: Request, session: UserDb):
    user = request.state.user
    result = await session.execute(select(TenantMembership).where(TenantMembership.user_id == user.id))
    memberships = result.scalars().all()
    out = []
    for m in memberships:
        t_result = await session.execute(select(Tenant).where(Tenant.id == m.tenant_id))
        t = t_result.scalar_one_or_none()
        if t:
            out.append(
                {"tenant_id": str(t.id), "name": t.name, "role": m.role, "status": m.status}
            )
    return {"tenants": out}


@router.post("")
async def create_tenant(request: Request, body: TenantCreate, session: UserDb):
    user = request.state.user
    membership_count = await session.scalar(
        select(func.count()).select_from(TenantMembership).where(TenantMembership.user_id == user.id),
    ) or 0
    if membership_count > 0:
        is_platform = await session.scalar(
            select(func.count()).select_from(TenantMembership).where(
                TenantMembership.user_id == user.id,
                TenantMembership.role == "platform_admin",
            ),
        )
        if not is_platform:
            raise HTTPException(status_code=403, detail="Only platform_admin can create more tenants")

    tenant = Tenant(name=body.name, industry=body.industry, config_json=body.config_json)
    session.add(tenant)
    await session.flush()
    role = "tenant_admin" if membership_count == 0 else "tenant_admin"
    session.add(
        TenantMembership(tenant_id=tenant.id, user_id=user.id, role=role, status="active"),
    )
    return {"id": str(tenant.id), "name": tenant.name}


@router.get("/current")
async def get_current_tenant(request: Request, session: DbSession):
    tid = request.state.tenant_id
    result = await session.execute(select(Tenant).where(Tenant.id == tid))
    t = result.scalar_one_or_none()
    if not t:
        raise HTTPException(status_code=404)
    return {
        "id": str(t.id),
        "name": t.name,
        "logo_url": t.logo_url,
        "industry": t.industry,
        "config_json": t.config_json,
    }


@router.patch("/current", dependencies=[Depends(require_roles("tenant_admin", "platform_admin"))])
async def update_current_tenant(request: Request, body: TenantUpdate, session: DbSession):
    tid = request.state.tenant_id
    result = await session.execute(select(Tenant).where(Tenant.id == tid))
    t = result.scalar_one_or_none()
    if not t:
        raise HTTPException(status_code=404)
    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(t, k, v)
    await session.flush()
    return {"id": str(t.id), "name": t.name}
