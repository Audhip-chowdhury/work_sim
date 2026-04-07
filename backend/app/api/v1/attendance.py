import uuid
from datetime import date, time

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import AttendanceRecord, Employee
from app.services.activity_service import record_activity

router = APIRouter(prefix="/attendance", tags=["attendance"])


class ClockPayload(BaseModel):
    employee_id: uuid.UUID
    work_date: date
    clock_in: time | None = None
    clock_out: time | None = None
    status: str = "present"


@router.post("/clock")
async def clock(request: Request, body: ClockPayload, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Employee).where(Employee.id == body.employee_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404)
    result = await session.execute(
        select(AttendanceRecord).where(
            AttendanceRecord.employee_id == body.employee_id,
            AttendanceRecord.work_date == body.work_date,
        )
    )
    rec = result.scalar_one_or_none()
    if rec:
        rec.clock_in = body.clock_in or rec.clock_in
        rec.clock_out = body.clock_out or rec.clock_out
        rec.status = body.status
    else:
        rec = AttendanceRecord(
            tenant_id=tid,
            employee_id=body.employee_id,
            work_date=body.work_date,
            clock_in=body.clock_in,
            clock_out=body.clock_out,
            status=body.status,
        )
        session.add(rec)
    await session.flush()
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="attendance",
        action_type="upsert",
        action_detail="attendance_record",
        entity_type="attendance_record",
        entity_id=rec.id,
        started_at=None,
    )
    return {"id": str(rec.id)}


@router.get("")
async def list_attendance(session: DbSession, employee_id: uuid.UUID | None = None):
    q = select(AttendanceRecord)
    if employee_id:
        q = q.where(AttendanceRecord.employee_id == employee_id)
    result = await session.execute(q)
    rows = result.scalars().all()
    return {
        "records": [
            {
                "id": str(r.id),
                "employee_id": str(r.employee_id),
                "work_date": r.work_date.isoformat(),
                "status": r.status,
            }
            for r in rows
        ]
    }
