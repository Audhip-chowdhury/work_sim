from fastapi import APIRouter, Request
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import TenantMembership

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me")
async def me(request: Request, session: DbSession):
    user = request.state.user
    tid = request.state.tenant_id
    result = await session.execute(
        select(TenantMembership).where(TenantMembership.tenant_id == tid, TenantMembership.user_id == user.id)
    )
    m = result.scalar_one()
    return {
        "user": {"id": str(user.id), "email": user.email, "name": user.name},
        "tenant_id": str(tid),
        "role": m.role,
    }
