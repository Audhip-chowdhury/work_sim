"""Generate baseline practice scenarios (leave applications, etc.)."""

import random
import uuid
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Employee, LeaveRequest
from app.services.webhook_emitter import emit_webhook


async def run_scenario_tick(session: AsyncSession, tenant_id: uuid.UUID) -> int:
    """Create a small batch of synthetic leave requests if few are pending. Returns count created."""
    result = await session.execute(
        select(LeaveRequest).where(LeaveRequest.tenant_id == tenant_id, LeaveRequest.status == "pending")
    )
    pending = len(result.scalars().all())
    if pending >= 5:
        return 0

    result = await session.execute(
        select(Employee).where(Employee.tenant_id == tenant_id, Employee.status == "active").limit(50)
    )
    employees = result.scalars().all()
    if not employees:
        return 0

    created = 0
    for _ in range(min(3, max(0, 5 - pending))):
        emp = random.choice(employees)
        start = date.today() + timedelta(days=random.randint(1, 14))
        end = start + timedelta(days=random.randint(0, 3))
        lr = LeaveRequest(
            tenant_id=tenant_id,
            employee_id=emp.id,
            type=random.choice(["casual", "sick", "earned"]),
            start_date=start,
            end_date=end,
            reason="Auto-generated practice request",
            status="pending",
        )
        session.add(lr)
        created += 1

    await emit_webhook(
        "scenario.leave_requests_generated",
        {"tenant_id": str(tenant_id), "count": created},
    )
    return created
