import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import Employee, LeaveBalance, LeavePolicy, LeaveRequest
from app.services.activity_service import record_activity
from app.services.webhook_emitter import emit_webhook

router = APIRouter(prefix="/leave", tags=["leave"])


class LeavePolicyCreate(BaseModel):
    type: str
    accrual_rules_json: dict[str, Any] = Field(default_factory=dict)
    carry_forward_limit: int | None = None
    applicable_to_json: dict[str, Any] = Field(default_factory=dict)


class LeaveRequestCreate(BaseModel):
    employee_id: uuid.UUID
    type: str
    start_date: date
    end_date: date
    reason: str | None = None


class LeaveApprove(BaseModel):
    approver_comment: str | None = None


@router.get("/policies")
async def list_policies(session: DbSession):
    result = await session.execute(select(LeavePolicy))
    rows = result.scalars().all()
    return {"policies": [{"id": str(p.id), "type": p.type} for p in rows]}


@router.post("/policies")
async def create_policy(request: Request, body: LeavePolicyCreate, session: DbSession):
    tid = request.state.tenant_id
    p = LeavePolicy(
        tenant_id=tid,
        type=body.type,
        accrual_rules_json=body.accrual_rules_json,
        carry_forward_limit=body.carry_forward_limit,
        applicable_to_json=body.applicable_to_json,
    )
    session.add(p)
    await session.flush()
    return {"id": str(p.id)}


@router.post("/requests")
async def create_request(request: Request, body: LeaveRequestCreate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    lr = LeaveRequest(
        tenant_id=tid,
        employee_id=body.employee_id,
        type=body.type,
        start_date=body.start_date,
        end_date=body.end_date,
        reason=body.reason,
        status="pending",
    )
    session.add(lr)
    await session.flush()
    await emit_webhook("leave.requested", {"tenant_id": str(tid), "leave_id": str(lr.id)})
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="leave",
        action_type="create",
        action_detail="leave_requested",
        entity_type="leave_request",
        entity_id=lr.id,
        started_at=None,
    )
    return {"id": str(lr.id)}


@router.get("/requests")
async def list_requests(session: DbSession):
    result = await session.execute(select(LeaveRequest))
    rows = result.scalars().all()
    return {
        "requests": [
            {
                "id": str(r.id),
                "employee_id": str(r.employee_id),
                "type": r.type,
                "status": r.status,
                "start_date": r.start_date.isoformat(),
                "end_date": r.end_date.isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/requests/{req_id}/approve")
async def approve_leave(req_id: uuid.UUID, request: Request, body: LeaveApprove, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(LeaveRequest).where(LeaveRequest.id == req_id))
    lr = result.scalar_one_or_none()
    if not lr:
        raise HTTPException(status_code=404)
    lr.status = "approved"
    lr.approved_by = user.id
    lr.approver_comment = body.approver_comment
    await session.flush()
    await emit_webhook("leave.approved", {"tenant_id": str(tid), "leave_id": str(lr.id)})
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="leave",
        action_type="approve",
        action_detail="leave_approved",
        entity_type="leave_request",
        entity_id=lr.id,
        started_at=None,
        score_kwargs={"sla_seconds": 86400},
    )
    return {"id": str(lr.id), "status": lr.status}


@router.post("/requests/{req_id}/reject")
async def reject_leave(req_id: uuid.UUID, request: Request, body: LeaveApprove, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(LeaveRequest).where(LeaveRequest.id == req_id))
    lr = result.scalar_one_or_none()
    if not lr:
        raise HTTPException(status_code=404)
    lr.status = "rejected"
    lr.approved_by = user.id
    lr.approver_comment = body.approver_comment
    await session.flush()
    await emit_webhook("leave.rejected", {"tenant_id": str(tid), "leave_id": str(lr.id)})
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="leave",
        action_type="reject",
        action_detail="leave_rejected",
        entity_type="leave_request",
        entity_id=lr.id,
        started_at=None,
    )
    return {"id": str(lr.id), "status": lr.status}


@router.get("/balances")
async def list_balances(session: DbSession):
    result = await session.execute(select(LeaveBalance))
    rows = result.scalars().all()
    return {
        "balances": [
            {"id": str(b.id), "employee_id": str(b.employee_id), "type": b.type, "balance": b.balance, "year": b.year}
            for b in rows
        ]
    }


@router.post("/balances/seed/{employee_id}")
async def seed_balance(employee_id: uuid.UUID, request: Request, session: DbSession):
    tid = request.state.tenant_id
    from datetime import datetime

    year = datetime.now().year
    for lt, bal in (("casual", 12), ("sick", 10), ("earned", 15)):
        b = LeaveBalance(
            tenant_id=tid,
            employee_id=employee_id,
            type=lt,
            balance=float(bal),
            year=year,
        )
        session.add(b)
    await session.flush()
    return {"ok": True}
