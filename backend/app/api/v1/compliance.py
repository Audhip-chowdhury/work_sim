import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Request
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import AuditTrail

router = APIRouter(prefix="/compliance", tags=["compliance"])


@router.get("/audit")
async def audit_trail(request: Request, session: DbSession, entity_type: str | None = None, limit: int = 100):
    q = select(AuditTrail).order_by(AuditTrail.timestamp.desc()).limit(min(limit, 500))
    if entity_type:
        q = q.where(AuditTrail.entity_type == entity_type)
    result = await session.execute(q)
    rows = result.scalars().all()
    return {
        "entries": [
            {
                "id": str(e.id),
                "entity_type": e.entity_type,
                "entity_id": str(e.entity_id),
                "action": e.action,
                "timestamp": e.timestamp.isoformat(),
                "changes": e.changes_json,
            }
            for e in rows
        ]
    }


@router.post("/audit/log")
async def log_audit(request: Request, session: DbSession, body: dict[str, Any]):
    tid = request.state.tenant_id
    user = request.state.user
    row = AuditTrail(
        tenant_id=tid,
        user_id=user.id,
        entity_type=body.get("entity_type", "unknown"),
        entity_id=uuid.UUID(body["entity_id"]) if body.get("entity_id") else uuid.uuid4(),
        action=body.get("action", "note"),
        changes_json=body.get("changes", {}),
        timestamp=datetime.now(tz=timezone.utc),
    )
    session.add(row)
    await session.flush()
    return {"id": str(row.id)}
