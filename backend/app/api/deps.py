import asyncio
import uuid
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.security import parse_uuid, verify_firebase_id_token
from app.db.rls import set_tenant_context
from app.db.session import AsyncSessionLocal
from app.models import TenantMembership, User

settings = get_settings()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


async def get_tenant_session(
    request: Request,
    x_tenant_id: str = Header(..., alias="X-Tenant-ID"),
    authorization: str | None = Header(None),
    x_dev_user_id: str | None = Header(None, alias="X-Dev-User-Id"),
    x_dev_user_email: str | None = Header(None, alias="X-Dev-User-Email"),
    x_dev_user_name: str | None = Header(None, alias="X-Dev-User-Name"),
) -> AsyncGenerator[AsyncSession, None]:
    tid = parse_uuid(x_tenant_id)
    if not tid:
        raise HTTPException(status_code=400, detail="Invalid X-Tenant-ID")

    async with AsyncSessionLocal() as session:
        user: User | None = None
        if settings.debug_auth and x_dev_user_id:
            uid = parse_uuid(x_dev_user_id)
            if not uid:
                raise HTTPException(status_code=400, detail="Invalid X-Dev-User-Id")
            result = await session.execute(select(User).where(User.id == uid))
            user = result.scalar_one_or_none()
            if not user:
                user = User(
                    id=uid,
                    email=x_dev_user_email or f"dev-{uid}@example.com",
                    name=x_dev_user_name or "Dev User",
                )
                session.add(user)
                await session.flush()
        elif x_dev_user_id and not settings.debug_auth:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="DEBUG_AUTH is off; add DEBUG_AUTH=1 to backend .env and restart the API",
            )
        else:
            if not authorization or not authorization.startswith("Bearer "):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=(
                        "Missing bearer token. Local dev: set DEBUG_AUTH=1 in backend .env, restart API, "
                        "use Dev sign-in in the UI (opening this URL in a new tab sends no auth headers)."
                    ),
                )
            token = authorization.split(" ", 1)[1]
            try:
                claims = await asyncio.to_thread(verify_firebase_id_token, token, settings.firebase_project_id)
            except ValueError as e:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from e

            firebase_uid = claims.get("uid") or claims.get("sub")
            email = claims.get("email") or ""
            name = claims.get("name") or email or "User"

            result = await session.execute(select(User).where(User.firebase_uid == firebase_uid))
            user = result.scalar_one_or_none()
            if not user and email:
                result = await session.execute(select(User).where(User.email == email))
                user = result.scalar_one_or_none()
            if not user:
                user = User(
                    firebase_uid=firebase_uid,
                    email=email or f"{firebase_uid}@firebase.local",
                    name=name,
                )
                session.add(user)
                await session.flush()
            elif firebase_uid and user.firebase_uid != firebase_uid:
                user.firebase_uid = firebase_uid
                await session.flush()

        assert user is not None
        result = await session.execute(
            select(TenantMembership).where(
                TenantMembership.tenant_id == tid,
                TenantMembership.user_id == user.id,
                TenantMembership.status == "active",
            )
        )
        membership = result.scalar_one_or_none()
        if not membership:
            raise HTTPException(status_code=403, detail="Not a member of this tenant")

        await set_tenant_context(session, str(tid), str(user.id))
        request.state.user = user
        request.state.tenant_id = tid
        request.state.membership_role = membership.role

        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


DbSession = Annotated[AsyncSession, Depends(get_tenant_session)]


async def get_user_session(
    request: Request,
    authorization: str | None = Header(None),
    x_dev_user_id: str | None = Header(None, alias="X-Dev-User-Id"),
    x_dev_user_email: str | None = Header(None, alias="X-Dev-User-Email"),
    x_dev_user_name: str | None = Header(None, alias="X-Dev-User-Name"),
) -> AsyncGenerator[AsyncSession, None]:
    """Authenticate user only (no tenant). For tenant list and bootstrap."""
    async with AsyncSessionLocal() as session:
        user: User | None = None
        if settings.debug_auth and x_dev_user_id:
            uid = parse_uuid(x_dev_user_id)
            if not uid:
                raise HTTPException(status_code=400, detail="Invalid X-Dev-User-Id")
            result = await session.execute(select(User).where(User.id == uid))
            user = result.scalar_one_or_none()
            if not user:
                user = User(
                    id=uid,
                    email=x_dev_user_email or f"dev-{uid}@example.com",
                    name=x_dev_user_name or "Dev User",
                )
                session.add(user)
                await session.flush()
        elif x_dev_user_id and not settings.debug_auth:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="DEBUG_AUTH is off; add DEBUG_AUTH=1 to backend .env and restart the API",
            )
        else:
            if not authorization or not authorization.startswith("Bearer "):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=(
                        "Missing bearer token. Local dev: set DEBUG_AUTH=1 in backend .env, restart API, "
                        "use Dev sign-in in the UI (opening this URL in a new tab sends no auth headers)."
                    ),
                )
            token = authorization.split(" ", 1)[1]
            try:
                claims = await asyncio.to_thread(verify_firebase_id_token, token, settings.firebase_project_id)
            except ValueError as e:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from e
            firebase_uid = claims.get("uid") or claims.get("sub")
            email = claims.get("email") or ""
            name = claims.get("name") or email or "User"
            result = await session.execute(select(User).where(User.firebase_uid == firebase_uid))
            user = result.scalar_one_or_none()
            if not user and email:
                result = await session.execute(select(User).where(User.email == email))
                user = result.scalar_one_or_none()
            if not user:
                user = User(
                    firebase_uid=firebase_uid,
                    email=email or f"{firebase_uid}@firebase.local",
                    name=name,
                )
                session.add(user)
                await session.flush()
            elif firebase_uid and user.firebase_uid != firebase_uid:
                user.firebase_uid = firebase_uid
                await session.flush()

        assert user is not None
        request.state.user = user
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


UserDb = Annotated[AsyncSession, Depends(get_user_session)]


def require_roles(*allowed: str):
    """Role enforcement guard. Disabled while enforce_roles=False (MVP mode)."""
    async def _inner(request: Request) -> None:
        if not settings.enforce_roles:
            return
        role = getattr(request.state, "membership_role", None)
        if role == "platform_admin":
            return
        if role not in allowed:
            raise HTTPException(status_code=403, detail="Insufficient role")

    return _inner
