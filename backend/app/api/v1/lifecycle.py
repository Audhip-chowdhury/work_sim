import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import Employee, EmployeeLifecycleEvent
from app.services.activity_service import record_activity

router = APIRouter(prefix="/lifecycle", tags=["lifecycle"])


class LifecycleCreate(BaseModel):
    event_type: str
    payload_json: dict[str, Any] = Field(default_factory=dict)


@router.post("/{employee_id}")
async def create_lifecycle(employee_id: uuid.UUID, request: Request, body: LifecycleCreate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Employee).where(Employee.id == employee_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404)
    ev = EmployeeLifecycleEvent(
        tenant_id=tid,
        employee_id=employee_id,
        event_type=body.event_type,
        payload_json=body.payload_json,
        status="completed",
        initiated_by=user.id,
    )
    session.add(ev)
    if body.event_type == "terminate":
        emp = await session.get(Employee, employee_id)
        if emp:
            emp.status = "terminated"
    elif body.event_type == "promote":
        emp = await session.get(Employee, employee_id)
        if emp and body.payload_json.get("new_job_id"):
            emp.job_id = uuid.UUID(str(body.payload_json["new_job_id"]))
    await session.flush()
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="hr_ops",
        action_type="create",
        action_detail="lifecycle_" + body.event_type,
        entity_type="employee",
        entity_id=employee_id,
        started_at=None,
    )
    return {"id": str(ev.id)}


@router.get("/{employee_id}")
async def list_lifecycle(employee_id: uuid.UUID, session: DbSession):
    result = await session.execute(
        select(EmployeeLifecycleEvent).where(EmployeeLifecycleEvent.employee_id == employee_id),
    )
    rows = result.scalars().all()
    return {
        "events": [
            {"id": str(e.id), "event_type": e.event_type, "status": e.status, "payload": e.payload_json}
            for e in rows
        ]
    }
