import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import ActivityLog
from app.services.scenario_generator import run_scenario_tick
from app.services.scoring_engine import score_action

router = APIRouter(prefix="/workers", tags=["workers"])


class PayslipValidateBody(BaseModel):
    payslip_id: uuid.UUID


class ComputeScoreBody(BaseModel):
    activity_log_id: uuid.UUID


@router.post("/compute-score")
async def compute_score(
    body: ComputeScoreBody,
    session: DbSession,
):
    """Recompute score for an activity log (dev: same as tenant session)."""
    result = await session.execute(select(ActivityLog).where(ActivityLog.id == body.activity_log_id))
    log_row = result.scalar_one_or_none()
    if not log_row:
        raise HTTPException(status_code=404)
    composite, _ = score_action(
        required_fields_filled=10,
        required_fields_total=10,
        accuracy_fields_correct=10,
        accuracy_fields_total=10,
        elapsed_seconds=(log_row.duration_seconds or 0),
        sla_seconds=86400,
        process_checklist_met=4,
        process_checklist_total=4,
    )
    log_row.quality_score = composite
    await session.flush()
    return {"id": str(log_row.id), "quality_score": composite}


@router.post("/generate-scenarios")
async def generate_scenarios(request: Request, session: DbSession):
    tid = request.state.tenant_id
    n = await run_scenario_tick(session, tid)
    await session.flush()
    return {"generated": n}


@router.post("/validate-payslip")
async def validate_payslip_placeholder(body: PayslipValidateBody):
    return {"payslip_id": str(body.payslip_id), "status": "not_implemented_mvp"}
