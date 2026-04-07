import uuid

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import InboxTask, Notification

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
async def list_notifications(request: Request, session: DbSession):
    user = request.state.user
    result = await session.execute(
        select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc())
    )
    rows = result.scalars().all()
    return {
        "notifications": [
            {
                "id": str(n.id),
                "type": n.type,
                "title": n.title,
                "read": n.read,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in rows
        ]
    }


@router.post("/{notification_id}/read")
async def mark_read(notification_id: uuid.UUID, request: Request, session: DbSession):
    user = request.state.user
    result = await session.execute(
        select(Notification).where(Notification.id == notification_id, Notification.user_id == user.id)
    )
    n = result.scalar_one_or_none()
    if not n:
        raise HTTPException(status_code=404)
    n.read = True
    await session.flush()
    return {"ok": True}


@router.get("/inbox")
async def list_inbox(request: Request, session: DbSession):
    user = request.state.user
    result = await session.execute(select(InboxTask).where(InboxTask.user_id == user.id))
    rows = result.scalars().all()
    return {
        "tasks": [
            {
                "id": str(t.id),
                "title": t.title,
                "type": t.type,
                "status": t.status,
                "priority": t.priority,
                "due_at": t.due_at.isoformat() if t.due_at else None,
            }
            for t in rows
        ]
    }


class TaskUpdate(BaseModel):
    status: str


@router.patch("/inbox/{task_id}")
async def update_inbox_task(task_id: uuid.UUID, request: Request, body: TaskUpdate, session: DbSession):
    user = request.state.user
    result = await session.execute(select(InboxTask).where(InboxTask.id == task_id, InboxTask.user_id == user.id))
    t = result.scalar_one_or_none()
    if not t:
        raise HTTPException(status_code=404)
    t.status = body.status
    await session.flush()
    return {"id": str(t.id), "status": t.status}
