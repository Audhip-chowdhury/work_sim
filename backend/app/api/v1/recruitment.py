import uuid
from datetime import date, datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import Application, Interview, JobPosting, Offer, Requisition
from app.services.activity_service import record_activity
from app.services.webhook_emitter import emit_webhook

router = APIRouter(prefix="/recruitment", tags=["recruitment"])

PIPELINE_STAGES = [
    "applied",
    "screened",
    "phone_screen",
    "interview",
    "assessment",
    "offer",
    "hired",
    "rejected",
]


class RequisitionCreate(BaseModel):
    department_id: uuid.UUID | None = None
    job_id: uuid.UUID | None = None
    headcount: int = 1


class JobPostingCreate(BaseModel):
    description: str
    requirements: str | None = None
    deadline: date | None = None


class ApplicationCreate(BaseModel):
    resume_url: str | None = None


class ApplicationStageUpdate(BaseModel):
    stage: str


class InterviewCreate(BaseModel):
    scheduled_at: datetime
    format: str = "video"
    panel_json: list[Any] = Field(default_factory=list)


class FeedbackUpdate(BaseModel):
    feedback_json: dict[str, Any]


class OfferCreate(BaseModel):
    compensation_json: dict[str, Any] = Field(default_factory=dict)
    start_date: date | None = None


class OfferRespond(BaseModel):
    status: str  # accepted | declined


# Requisitions
@router.post("/requisitions")
async def create_requisition(request: Request, body: RequisitionCreate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    r = Requisition(
        tenant_id=tid,
        created_by=user.id,
        department_id=body.department_id,
        job_id=body.job_id,
        headcount=body.headcount,
        status="draft",
    )
    session.add(r)
    await session.flush()
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="recruitment",
        action_type="create",
        action_detail="requisition_created",
        entity_type="requisition",
        entity_id=r.id,
        started_at=None,
    )
    return {"id": str(r.id), "status": r.status}


@router.post("/requisitions/{req_id}/submit")
async def submit_requisition(req_id: uuid.UUID, request: Request, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Requisition).where(Requisition.id == req_id))
    r = result.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404)
    r.status = "pending_approval"
    await session.flush()
    await record_activity(session, tenant_id=tid, user_id=user.id, role=request.state.membership_role, module="recruitment", action_type="update", action_detail="requisition_submitted", entity_type="requisition", entity_id=r.id, started_at=None)
    return {"id": str(r.id), "status": r.status}


@router.post("/requisitions/{req_id}/approve")
async def approve_requisition(req_id: uuid.UUID, request: Request, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Requisition).where(Requisition.id == req_id))
    r = result.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404)
    r.status = "approved"
    await session.flush()
    await emit_webhook("requisition.approved", {"tenant_id": str(tid), "requisition_id": str(r.id)})
    await record_activity(session, tenant_id=tid, user_id=user.id, role=request.state.membership_role, module="recruitment", action_type="approve", action_detail="requisition_approved", entity_type="requisition", entity_id=r.id, started_at=None)
    return {"id": str(r.id), "status": r.status}


@router.post("/requisitions/{req_id}/postings")
async def create_posting(req_id: uuid.UUID, request: Request, body: JobPostingCreate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Requisition).where(Requisition.id == req_id))
    r = result.scalar_one_or_none()
    if not r or r.status not in ("approved", "published"):
        raise HTTPException(status_code=400, detail="Requisition not approved")
    p = JobPosting(
        tenant_id=tid,
        requisition_id=req_id,
        description=body.description,
        requirements=body.requirements,
        deadline=body.deadline,
        status="published",
    )
    session.add(p)
    r.status = "published"
    await session.flush()
    await record_activity(session, tenant_id=tid, user_id=user.id, role=request.state.membership_role, module="recruitment", action_type="create", action_detail="job_posted", entity_type="job_posting", entity_id=p.id, started_at=None)
    return {"id": str(p.id)}


@router.get("/postings")
async def list_postings(session: DbSession):
    result = await session.execute(select(JobPosting).where(JobPosting.status == "published"))
    rows = result.scalars().all()
    return {
        "postings": [
            {
                "id": str(p.id),
                "requisition_id": str(p.requisition_id),
                "description": p.description[:200],
                "deadline": p.deadline.isoformat() if p.deadline else None,
            }
            for p in rows
        ]
    }


@router.post("/postings/{posting_id}/apply")
async def apply(posting_id: uuid.UUID, request: Request, body: ApplicationCreate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(JobPosting).where(JobPosting.id == posting_id))
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=404)
    dup = await session.execute(
        select(Application).where(Application.posting_id == posting_id, Application.candidate_user_id == user.id)
    )
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Already applied")
    a = Application(
        tenant_id=tid,
        posting_id=posting_id,
        candidate_user_id=user.id,
        resume_url=body.resume_url,
        stage="applied",
        applied_at=datetime.now(tz=timezone.utc),
    )
    session.add(a)
    await session.flush()
    await emit_webhook("application.received", {"tenant_id": str(tid), "application_id": str(a.id)})
    await record_activity(session, tenant_id=tid, user_id=user.id, role="employee", module="recruitment", action_type="create", action_detail="application_submitted", entity_type="application", entity_id=a.id, started_at=None)
    return {"id": str(a.id), "stage": a.stage}


@router.get("/applications")
async def list_applications(session: DbSession):
    result = await session.execute(select(Application))
    rows = result.scalars().all()
    return {"applications": [{"id": str(a.id), "stage": a.stage, "posting_id": str(a.posting_id)} for a in rows]}


@router.patch("/applications/{app_id}/stage")
async def move_stage(app_id: uuid.UUID, request: Request, body: ApplicationStageUpdate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    if body.stage not in PIPELINE_STAGES:
        raise HTTPException(status_code=400, detail="Invalid stage")
    result = await session.execute(select(Application).where(Application.id == app_id))
    a = result.scalar_one_or_none()
    if not a:
        raise HTTPException(status_code=404)
    a.stage = body.stage
    if body.stage == "rejected":
        a.status = "rejected"
    await session.flush()
    await emit_webhook(
        "application.stage_changed",
        {"tenant_id": str(tid), "application_id": str(a.id), "stage": a.stage},
    )
    await record_activity(session, tenant_id=tid, user_id=user.id, role=request.state.membership_role, module="recruitment", action_type="update", action_detail="pipeline_move", entity_type="application", entity_id=a.id, started_at=None)
    return {"id": str(a.id), "stage": a.stage}


@router.post("/applications/{app_id}/interviews")
async def schedule_interview(app_id: uuid.UUID, request: Request, body: InterviewCreate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Application).where(Application.id == app_id))
    a = result.scalar_one_or_none()
    if not a:
        raise HTTPException(status_code=404)
    iv = Interview(
        tenant_id=tid,
        application_id=app_id,
        scheduled_at=body.scheduled_at,
        format=body.format,
        panel_json=body.panel_json,
    )
    session.add(iv)
    await session.flush()
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="recruitment",
        action_type="create",
        action_detail="interview_scheduled",
        entity_type="interview",
        entity_id=iv.id,
        started_at=None,
    )
    return {"id": str(iv.id)}


@router.patch("/interviews/{interview_id}/feedback")
async def interview_feedback(interview_id: uuid.UUID, request: Request, body: FeedbackUpdate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Interview).where(Interview.id == interview_id))
    iv = result.scalar_one_or_none()
    if not iv:
        raise HTTPException(status_code=404)
    iv.feedback_json = body.feedback_json
    await session.flush()
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="recruitment",
        action_type="update",
        action_detail="interview_feedback",
        entity_type="interview",
        entity_id=iv.id,
        started_at=None,
    )
    return {"id": str(iv.id)}


@router.post("/applications/{app_id}/offers")
async def create_offer(app_id: uuid.UUID, request: Request, body: OfferCreate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Application).where(Application.id == app_id))
    a = result.scalar_one_or_none()
    if not a:
        raise HTTPException(status_code=404)
    o = Offer(
        tenant_id=tid,
        application_id=app_id,
        compensation_json=body.compensation_json,
        start_date=body.start_date,
        status="draft",
    )
    session.add(o)
    await session.flush()
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="recruitment",
        action_type="create",
        action_detail="offer_created",
        entity_type="offer",
        entity_id=o.id,
        started_at=None,
    )
    return {"id": str(o.id)}


@router.post("/offers/{offer_id}/send")
async def send_offer(offer_id: uuid.UUID, request: Request, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Offer).where(Offer.id == offer_id))
    o = result.scalar_one_or_none()
    if not o:
        raise HTTPException(status_code=404)
    o.status = "sent"
    o.sent_at = datetime.now(tz=timezone.utc)
    await session.flush()
    await emit_webhook("offer.sent", {"tenant_id": str(tid), "offer_id": str(o.id)})
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="recruitment",
        action_type="update",
        action_detail="offer_sent",
        entity_type="offer",
        entity_id=o.id,
        started_at=None,
    )
    return {"id": str(o.id), "status": o.status}


@router.post("/offers/{offer_id}/respond")
async def respond_offer(offer_id: uuid.UUID, request: Request, body: OfferRespond, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Offer).where(Offer.id == offer_id))
    o = result.scalar_one_or_none()
    if not o:
        raise HTTPException(status_code=404)
    app_row = await session.execute(select(Application).where(Application.id == o.application_id))
    a = app_row.scalar_one()
    if a.candidate_user_id != user.id:
        raise HTTPException(status_code=403)
    if body.status not in ("accepted", "declined"):
        raise HTTPException(status_code=400)
    o.status = body.status
    o.responded_at = datetime.now(tz=timezone.utc)
    if body.status == "accepted":
        a.stage = "hired"
    await session.flush()
    await emit_webhook("offer." + body.status, {"tenant_id": str(tid), "offer_id": str(o.id)})
    return {"id": str(o.id), "status": o.status}


@router.post("/applications/{app_id}/onboarding-handoff")
async def onboarding_handoff(app_id: uuid.UUID, request: Request, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    from app.models import InboxTask, TenantMembership

    result = await session.execute(select(Application).where(Application.id == app_id))
    a = result.scalar_one_or_none()
    if not a:
        raise HTTPException(status_code=404)
    target_roles = ("hr_ops", "tenant_admin")
    hr = await session.execute(
        select(TenantMembership).where(
            TenantMembership.tenant_id == tid,
            TenantMembership.role.in_(target_roles),
            TenantMembership.status == "active",
        )
    )
    assignees = list(hr.scalars().all())
    if not assignees:
        r2 = await session.execute(
            select(TenantMembership).where(
                TenantMembership.tenant_id == tid,
                TenantMembership.status == "active",
            )
        )
        assignees = list(r2.scalars().all())[:3]
    for m in assignees:
        session.add(
            InboxTask(
                tenant_id=tid,
                user_id=m.user_id,
                type="onboarding_handoff",
                title=f"Onboarding handoff for application {app_id}",
                entity_type="application",
                entity_id=app_id,
                status="open",
            )
        )
    await session.flush()
    await emit_webhook("recruitment.onboarding_handoff", {"tenant_id": str(tid), "application_id": str(app_id)})
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=request.state.membership_role,
        module="recruitment",
        action_type="create",
        action_detail="onboarding_handoff",
        entity_type="application",
        entity_id=a.id,
        started_at=None,
    )
    return {"ok": True, "tasks_created": len(assignees)}


@router.get("/my-applications")
async def my_applications(request: Request, session: DbSession):
    user = request.state.user
    result = await session.execute(select(Application).where(Application.candidate_user_id == user.id))
    rows = result.scalars().all()
    return {
        "applications": [
            {"id": str(a.id), "posting_id": str(a.posting_id), "stage": a.stage, "status": a.status}
            for a in rows
        ]
    }
