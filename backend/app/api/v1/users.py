import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from app.api.deps import DbSession, require_roles
from app.models import TenantMembership, User

router = APIRouter(prefix="/users", tags=["users"])


class UserInvite(BaseModel):
    email: EmailStr
    name: str
    role: str


@router.get("")
async def list_users(request: Request, session: DbSession):
    tid = request.state.tenant_id
    result = await session.execute(
        select(User)
        .join(TenantMembership, TenantMembership.user_id == User.id)
        .where(TenantMembership.tenant_id == tid),
    )
    users = result.scalars().unique().all()
    return {
        "users": [
            {"id": str(u.id), "email": u.email, "name": u.name, "firebase_uid": u.firebase_uid}
            for u in users
        ]
    }


@router.post("", dependencies=[Depends(require_roles("tenant_admin", "platform_admin"))])
async def invite_user(request: Request, body: UserInvite, session: DbSession):
    tid = request.state.tenant_id
    result = await session.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()
    if not user:
        user = User(email=body.email, name=body.name)
        session.add(user)
        await session.flush()
    existing = await session.execute(
        select(TenantMembership).where(TenantMembership.tenant_id == tid, TenantMembership.user_id == user.id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="User already in tenant")
    session.add(
        TenantMembership(tenant_id=tid, user_id=user.id, role=body.role, status="active"),
    )
    await session.flush()
    return {"id": str(user.id), "email": user.email}
