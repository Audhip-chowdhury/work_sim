import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ActivityLog
from app.services.scoring_engine import score_action


async def record_activity(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    role: str | None,
    module: str,
    action_type: str,
    action_detail: str,
    entity_type: str | None,
    entity_id: uuid.UUID | None,
    started_at: datetime | None,
    context: dict[str, Any] | None = None,
    score_kwargs: dict[str, Any] | None = None,
) -> ActivityLog:
    completed_at = datetime.now(tz=UTC)
    duration = None
    if started_at is not None:
        duration = int((completed_at - started_at).total_seconds())

    sk = score_kwargs or {}
    quality_score, factors = score_action(
        required_fields_filled=sk.get("required_fields_filled", 1),
        required_fields_total=sk.get("required_fields_total", 1),
        accuracy_fields_correct=sk.get("accuracy_fields_correct", 1),
        accuracy_fields_total=sk.get("accuracy_fields_total", 1),
        elapsed_seconds=float(duration) if duration is not None else None,
        sla_seconds=sk.get("sla_seconds"),
        process_checklist_met=sk.get("process_checklist_met", 1),
        process_checklist_total=sk.get("process_checklist_total", 1),
    )

    row = ActivityLog(
        tenant_id=tenant_id,
        user_id=user_id,
        role=role,
        module=module,
        action_type=action_type,
        action_detail=action_detail,
        entity_type=entity_type,
        entity_id=entity_id,
        started_at=started_at,
        completed_at=completed_at,
        duration_seconds=duration,
        quality_score=quality_score,
        quality_factors_json=factors,
        context_json=context or {},
        session_id=None,
    )
    session.add(row)
    await session.flush()
    return row
