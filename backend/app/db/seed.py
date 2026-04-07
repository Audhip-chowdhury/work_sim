"""
Seed Demo Corp with a single admin user (full access), org, 50 employees (mixed statuses),
leave, attendance, recruitment, workflows, inbox, audit.

Also prunes all users except the admin and reassigns FKs so the DB stays single-user.

Usage (from `backend/`):
  alembic upgrade head
  python -m app.db.seed
"""
from __future__ import annotations

import asyncio
import os
import uuid
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import delete, func, select, update

from app.db.rls import set_tenant_context
from app.db.session import AsyncSessionLocal
from app.models import (
    ActivityLog,
    Application,
    AttendanceRecord,
    AuditTrail,
    Department,
    Employee,
    EmployeeLifecycleEvent,
    GradeBand,
    HolidayCalendar,
    InboxTask,
    Interview,
    JobCatalog,
    JobPosting,
    LeaveBalance,
    LeavePolicy,
    LeaveRequest,
    Location,
    Notification,
    Offer,
    OrgPosition,
    Requisition,
    ScoringRule,
    Tenant,
    TenantMembership,
    User,
    WorkflowAction,
    WorkflowInstance,
    WorkflowTemplate,
)

ADMIN_EMAIL = os.environ.get("SEED_ADMIN_EMAIL", "admin@worksim.local")
ADMIN_NAME = os.environ.get("SEED_ADMIN_NAME", "Admin")
TARGET_EMPLOYEES = 50

# Mix of lifecycle states for UI / filter testing (50 entries cycle through)
EMPLOYEE_STATUSES = [
    "active",
    "active",
    "probation",
    "on_leave",
    "inactive",
    "terminated",
    "active",
    "probation",
    "on_leave",
    "inactive",
] * 5

# Attendance statuses for variety
ATTENDANCE_STATUSES = ["present", "present", "absent", "wfh", "half_day", "present"]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def _prune_non_admin_users(session, admin_id: uuid.UUID) -> None:
    """Single login: remove other users; reassign FKs inside each tenant (RLS)."""
    tenant_ids = list((await session.execute(select(Tenant.id))).scalars().all())
    for tid in tenant_ids:
        await set_tenant_context(session, str(tid), str(admin_id))
        await session.execute(
            update(Employee)
            .where(Employee.tenant_id == tid, Employee.user_id.isnot(None), Employee.user_id != admin_id)
            .values(user_id=None),
        )
        await session.execute(
            update(Application)
            .where(Application.tenant_id == tid, Application.candidate_user_id != admin_id)
            .values(candidate_user_id=admin_id),
        )
        await session.execute(
            update(Requisition).where(Requisition.tenant_id == tid, Requisition.created_by != admin_id).values(created_by=admin_id),
        )
        await session.execute(
            update(ActivityLog).where(ActivityLog.tenant_id == tid, ActivityLog.user_id != admin_id).values(user_id=admin_id),
        )
        await session.execute(
            update(Notification).where(Notification.tenant_id == tid, Notification.user_id != admin_id).values(user_id=admin_id),
        )
        await session.execute(
            update(InboxTask).where(InboxTask.tenant_id == tid, InboxTask.user_id != admin_id).values(user_id=admin_id),
        )
        await session.execute(
            update(WorkflowInstance)
            .where(WorkflowInstance.tenant_id == tid, WorkflowInstance.initiated_by.isnot(None), WorkflowInstance.initiated_by != admin_id)
            .values(initiated_by=admin_id),
        )
        await session.execute(
            update(WorkflowAction)
            .where(WorkflowAction.tenant_id == tid, WorkflowAction.actor_id.isnot(None), WorkflowAction.actor_id != admin_id)
            .values(actor_id=admin_id),
        )
        await session.execute(
            update(EmployeeLifecycleEvent)
            .where(
                EmployeeLifecycleEvent.tenant_id == tid,
                EmployeeLifecycleEvent.initiated_by.isnot(None),
                EmployeeLifecycleEvent.initiated_by != admin_id,
            )
            .values(initiated_by=admin_id),
        )
        await session.execute(
            update(LeaveRequest)
            .where(LeaveRequest.tenant_id == tid, LeaveRequest.approved_by.isnot(None), LeaveRequest.approved_by != admin_id)
            .values(approved_by=admin_id),
        )
        await session.execute(
            update(AuditTrail).where(AuditTrail.tenant_id == tid, AuditTrail.user_id.isnot(None), AuditTrail.user_id != admin_id).values(user_id=admin_id),
        )
        await session.execute(delete(TenantMembership).where(TenantMembership.tenant_id == tid, TenantMembership.user_id != admin_id))
    await session.execute(delete(User).where(User.id != admin_id))
    await session.flush()


async def seed() -> dict[str, str]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.email == ADMIN_EMAIL))
        user = result.scalar_one_or_none()
        if not user:
            user = User(email=ADMIN_EMAIL, name=ADMIN_NAME)
            session.add(user)
            await session.flush()

        await _prune_non_admin_users(session, user.id)

        result = await session.execute(select(Tenant).where(Tenant.name.in_(["Tomato", "Demo Corp"])))
        tenant = result.scalar_one_or_none()
        if not tenant:
            tenant = Tenant(name="Tomato", industry="Technology", config_json={})
            session.add(tenant)
            await session.flush()
        elif tenant.name == "Demo Corp":
            tenant.name = "Tomato"
            await session.flush()

        result = await session.execute(
            select(TenantMembership).where(
                TenantMembership.tenant_id == tenant.id,
                TenantMembership.user_id == user.id,
            ),
        )
        membership = result.scalar_one_or_none()
        if not membership:
            session.add(
                TenantMembership(
                    tenant_id=tenant.id,
                    user_id=user.id,
                    role="platform_admin",
                    status="active",
                ),
            )
        else:
            membership.role = "platform_admin"

        await set_tenant_context(session, str(tenant.id), str(user.id))

        if not await session.scalar(select(func.count()).select_from(Department).where(Department.tenant_id == tenant.id)):
            eng = Department(tenant_id=tenant.id, name="Engineering", level=0)
            hr_dept = Department(tenant_id=tenant.id, name="Human Resources", level=0)
            hr_short = Department(tenant_id=tenant.id, name="HR", level=0)
            session.add_all([eng, hr_dept, hr_short])
            await session.flush()
        else:
            if not await session.scalar(
                select(func.count()).select_from(Department).where(Department.tenant_id == tenant.id, Department.name == "HR"),
            ):
                session.add(Department(tenant_id=tenant.id, name="HR", level=0))
                await session.flush()

        result = await session.execute(
            select(Department).where(Department.tenant_id == tenant.id, Department.name == "Engineering"),
        )
        dept_eng = result.scalar_one()
        result = await session.execute(
            select(Department).where(Department.tenant_id == tenant.id, Department.name == "Human Resources"),
        )
        dept_hr = result.scalar_one()
        result = await session.execute(
            select(Department).where(Department.tenant_id == tenant.id, Department.name == "HR"),
        )
        dept_hr_org = result.scalar_one()

        # Org chart example for Organizational Structure: CEO (C-Suite) + HR Manager under HR
        ceo_res = await session.execute(
            select(OrgPosition).where(OrgPosition.tenant_id == tenant.id, OrgPosition.title == "CEO"),
        )
        ceo_pos = ceo_res.scalar_one_or_none()
        if not ceo_pos:
            ceo_pos = OrgPosition(
                tenant_id=tenant.id,
                title="CEO",
                grade_level=1,
                department_id=None,
                reports_to_id=None,
                description="Chief Executive Officer",
            )
            session.add(ceo_pos)
            await session.flush()
        else:
            ceo_pos.grade_level = 1
            ceo_pos.department_id = None
            ceo_pos.reports_to_id = None

        hr_mgr_res = await session.execute(
            select(OrgPosition).where(OrgPosition.tenant_id == tenant.id, OrgPosition.title == "HR Manager"),
        )
        hr_mgr_pos = hr_mgr_res.scalar_one_or_none()
        if not hr_mgr_pos:
            hr_mgr_pos = OrgPosition(
                tenant_id=tenant.id,
                title="HR Manager",
                grade_level=2,
                department_id=dept_hr_org.id,
                reports_to_id=ceo_pos.id,
                description="Human Resources Manager",
            )
            session.add(hr_mgr_pos)
        else:
            hr_mgr_pos.grade_level = 2
            hr_mgr_pos.department_id = dept_hr_org.id
            hr_mgr_pos.reports_to_id = ceo_pos.id

        if not await session.scalar(select(func.count()).select_from(Location).where(Location.tenant_id == tenant.id)):
            loc = Location(tenant_id=tenant.id, name="HQ", country="IN", timezone="Asia/Kolkata")
            session.add(loc)
            await session.flush()

        result = await session.execute(select(Location).where(Location.tenant_id == tenant.id).limit(1))
        loc = result.scalar_one()

        if not await session.scalar(select(func.count()).select_from(GradeBand).where(GradeBand.tenant_id == tenant.id)):
            session.add_all(
                [
                    GradeBand(
                        tenant_id=tenant.id,
                        code="G3",
                        name="Associate",
                        min_ctc=50000,
                        mid_ctc=60000,
                        max_ctc=70000,
                    ),
                    GradeBand(
                        tenant_id=tenant.id,
                        code="G4",
                        name="Senior Associate",
                        min_ctc=70000,
                        mid_ctc=80000,
                        max_ctc=95000,
                    ),
                ],
            )
            await session.flush()

        result = await session.execute(select(GradeBand).where(GradeBand.tenant_id == tenant.id, GradeBand.code == "G3"))
        g3 = result.scalar_one()

        if not await session.scalar(select(func.count()).select_from(JobCatalog).where(JobCatalog.tenant_id == tenant.id)):
            session.add_all(
                [
                    JobCatalog(tenant_id=tenant.id, title="Software Engineer", family="ENG", grade="G3"),
                    JobCatalog(tenant_id=tenant.id, title="HR Generalist", family="HR", grade="G3"),
                ],
            )
            await session.flush()

        result = await session.execute(
            select(JobCatalog).where(JobCatalog.tenant_id == tenant.id, JobCatalog.title == "Software Engineer"),
        )
        job_se = result.scalar_one()
        result = await session.execute(
            select(JobCatalog).where(JobCatalog.tenant_id == tenant.id, JobCatalog.title == "HR Generalist"),
        )
        job_hr = result.scalar_one()

        existing = await session.scalar(
            select(func.count()).select_from(Employee).where(Employee.tenant_id == tenant.id),
        )
        if (existing or 0) < TARGET_EMPLOYEES:
            for i in range((existing or 0), TARGET_EMPLOYEES):
                code = f"EMP{1000 + i}"
                dept = dept_eng if i % 2 == 0 else dept_hr
                job = job_se if dept.id == dept_eng.id else job_hr
                st = EMPLOYEE_STATUSES[i % len(EMPLOYEE_STATUSES)]
                emp = Employee(
                    tenant_id=tenant.id,
                    employee_code=code,
                    department_id=dept.id,
                    job_id=job.id,
                    grade_band_id=g3.id,
                    location_id=loc.id,
                    status=st,
                    hire_date=date(2024, 1, 1) + timedelta(days=i * 3),
                    personal_info_json={"first_name": f"Demo{i}", "last_name": f"User{i}", "seed_index": i},
                )
                session.add(emp)
            await session.flush()

        eres = await session.execute(
            select(Employee).where(Employee.tenant_id == tenant.id).order_by(Employee.employee_code),
        )
        all_emps = list(eres.scalars().all())
        for idx, emp in enumerate(all_emps):
            emp.status = EMPLOYEE_STATUSES[idx % len(EMPLOYEE_STATUSES)]
            if idx in (3, 17, 42):
                emp.department_id = None
                emp.job_id = job_se.id
            elif emp.department_id is None and idx not in (3, 17, 42):
                emp.department_id = dept_eng.id if idx % 2 == 0 else dept_hr.id
        if len(all_emps) >= 2 and all_emps[1].manager_id is None:
            all_emps[1].manager_id = all_emps[0].id

        if not await session.scalar(
            select(func.count()).select_from(LeavePolicy).where(LeavePolicy.tenant_id == tenant.id),
        ):
            session.add_all(
                [
                    LeavePolicy(
                        tenant_id=tenant.id,
                        type="casual",
                        accrual_rules_json={"annual": 12, "accrual": "monthly"},
                    ),
                    LeavePolicy(
                        tenant_id=tenant.id,
                        type="sick",
                        accrual_rules_json={"annual": 10},
                    ),
                ],
            )

        if not await session.scalar(
            select(func.count()).select_from(ScoringRule).where(ScoringRule.tenant_id == tenant.id),
        ):
            session.add_all(
                [
                    ScoringRule(tenant_id=tenant.id, module="recruitment", action_type="create", sla_seconds=86400),
                    ScoringRule(tenant_id=tenant.id, module="leave", action_type="approve", sla_seconds=86400),
                ],
            )

        tid = tenant.id
        emps = all_emps

        if emps and not await session.scalar(
            select(func.count()).select_from(EmployeeLifecycleEvent).where(EmployeeLifecycleEvent.tenant_id == tid),
        ):
            evs = []
            for i, e in enumerate(emps[:25]):
                kinds = ["hire_onboarding", "probation_start", "role_change", "transfer", "promotion"]
                evs.append(
                    EmployeeLifecycleEvent(
                        tenant_id=tid,
                        employee_id=e.id,
                        event_type=kinds[i % len(kinds)],
                        payload_json={"seed_index": i, "note": f"Demo event {i}"},
                        status="completed" if i % 4 else "pending",
                        initiated_by=user.id,
                    ),
                )
            session.add_all(evs)

        year = date.today().year
        for idx, e in enumerate(emps):
            for lt, bal in (("casual", 12.0 - (idx % 5)), ("sick", 8.0 - (idx % 3))):
                existing_lb = await session.execute(
                    select(LeaveBalance).where(
                        LeaveBalance.tenant_id == tid,
                        LeaveBalance.employee_id == e.id,
                        LeaveBalance.type == lt,
                        LeaveBalance.year == year,
                    ),
                )
                row = existing_lb.scalar_one_or_none()
                if row:
                    row.balance = float(bal)
                else:
                    session.add(
                        LeaveBalance(tenant_id=tid, employee_id=e.id, type=lt, balance=float(bal), year=year),
                    )

        if not await session.scalar(select(func.count()).select_from(LeaveRequest).where(LeaveRequest.tenant_id == tid)):
            req_statuses = ["pending", "pending", "approved", "approved", "rejected", "pending"]
            for i, e in enumerate(emps[:18]):
                st = req_statuses[i % len(req_statuses)]
                start = date.today() - timedelta(days=10 - (i % 7))
                end_d = start + timedelta(days=i % 3)
                lr = LeaveRequest(
                    tenant_id=tid,
                    employee_id=e.id,
                    type="casual" if i % 2 == 0 else "sick",
                    start_date=start,
                    end_date=end_d,
                    reason=f"Seeded leave #{i} ({st})",
                    status=st,
                )
                if st == "approved":
                    lr.approved_by = user.id
                    lr.approver_comment = "Auto-approved seed"
                elif st == "rejected":
                    lr.approved_by = user.id
                    lr.approver_comment = "Seed rejection"
                session.add(lr)

        if not await session.scalar(select(func.count()).select_from(AttendanceRecord).where(AttendanceRecord.tenant_id == tid)):
            for ei, e in enumerate(emps[:20]):
                for d_offset in range(5):
                    wd = date.today() - timedelta(days=d_offset + ei % 2)
                    st = ATTENDANCE_STATUSES[(ei + d_offset) % len(ATTENDANCE_STATUSES)]
                    exists = await session.scalar(
                        select(func.count())
                        .select_from(AttendanceRecord)
                        .where(
                            AttendanceRecord.tenant_id == tid,
                            AttendanceRecord.employee_id == e.id,
                            AttendanceRecord.work_date == wd,
                        ),
                    )
                    if exists:
                        continue
                    cin = time(9, 30) if st in ("present", "wfh", "half_day") else None
                    cout = time(18, 0) if st in ("present", "wfh") else None
                    session.add(
                        AttendanceRecord(
                            tenant_id=tid,
                            employee_id=e.id,
                            work_date=wd,
                            clock_in=cin,
                            clock_out=cout,
                            status=st,
                            timesheet_json={"seed": True, "employee_index": ei},
                        ),
                    )

        if not await session.scalar(select(func.count()).select_from(HolidayCalendar).where(HolidayCalendar.tenant_id == tid)):
            session.add_all(
                [
                    HolidayCalendar(tenant_id=tid, location_id=loc.id, date=date(2026, 1, 26), name="Republic Day"),
                    HolidayCalendar(tenant_id=tid, location_id=loc.id, date=date(2026, 8, 15), name="Independence Day"),
                ],
            )

        if not await session.scalar(select(func.count()).select_from(Requisition).where(Requisition.tenant_id == tid)):
            req = Requisition(
                tenant_id=tid,
                created_by=user.id,
                department_id=dept_eng.id,
                job_id=job_se.id,
                headcount=2,
                status="published",
                approval_chain_json={"seed": True},
            )
            session.add(req)
            await session.flush()
            posting = JobPosting(
                tenant_id=tid,
                requisition_id=req.id,
                description="We are hiring software engineers for the demo tenant. Python, SQL, and teamwork.",
                requirements="2+ years experience; comfortable with FastAPI or similar.",
                deadline=date(2026, 12, 31),
                status="published",
            )
            session.add(posting)
            await session.flush()
            app1 = Application(
                tenant_id=tid,
                posting_id=posting.id,
                candidate_user_id=user.id,
                resume_url="https://example.com/resume.pdf",
                status="active",
                stage="interview",
                applied_at=_utcnow(),
            )
            session.add(app1)
            await session.flush()
            session.add(
                Interview(
                    tenant_id=tid,
                    application_id=app1.id,
                    scheduled_at=_utcnow(),
                    panel_json=[{"name": "Demo Manager", "role": "hiring_manager"}],
                    format="video",
                    feedback_json={},
                    status="scheduled",
                ),
            )
            session.add(
                Offer(
                    tenant_id=tid,
                    application_id=app1.id,
                    compensation_json={"currency": "INR", "annual_ctc": 1200000},
                    start_date=date(2026, 5, 1),
                    status="draft",
                ),
            )
            app2 = Application(
                tenant_id=tid,
                posting_id=posting.id,
                candidate_user_id=user.id,
                resume_url=None,
                status="active",
                stage="screened",
                applied_at=_utcnow(),
            )
            session.add(app2)

        if not await session.scalar(select(func.count()).select_from(Notification).where(Notification.tenant_id == tid)):
            session.add(
                Notification(
                    tenant_id=tid,
                    user_id=user.id,
                    type="task",
                    title="Review leave request",
                    message="A seeded leave request is waiting in the queue.",
                    entity_type="leave_request",
                    read=False,
                ),
            )

        if not await session.scalar(select(func.count()).select_from(InboxTask).where(InboxTask.tenant_id == tid)):
            session.add(
                InboxTask(
                    tenant_id=tid,
                    user_id=user.id,
                    type="approval",
                    title="Approve demo requisition",
                    entity_type="requisition",
                    priority="normal",
                    status="open",
                    due_at=_utcnow(),
                ),
            )

        if not await session.scalar(select(func.count()).select_from(ActivityLog).where(ActivityLog.tenant_id == tid)):
            now = _utcnow()
            session.add(
                ActivityLog(
                    tenant_id=tid,
                    user_id=user.id,
                    role="platform_admin",
                    module="recruitment",
                    action_type="create",
                    action_detail="seed_activity",
                    entity_type="tenant",
                    entity_id=tid,
                    started_at=now,
                    completed_at=now,
                    duration_seconds=1,
                    quality_score=0.85,
                    quality_factors_json={"completeness": 0.9},
                    context_json={"source": "seed"},
                ),
            )

        if emps and not await session.scalar(select(func.count()).select_from(AuditTrail).where(AuditTrail.tenant_id == tid)):
            session.add(
                AuditTrail(
                    tenant_id=tid,
                    user_id=user.id,
                    entity_type="employee",
                    entity_id=emps[0].id,
                    action="update",
                    changes_json={"field": "personal_info_json", "note": "seed audit row"},
                    ip_address="127.0.0.1",
                    timestamp=_utcnow(),
                ),
            )

        if not await session.scalar(select(func.count()).select_from(WorkflowTemplate).where(WorkflowTemplate.tenant_id == tid)):
            lr_row = await session.execute(select(LeaveRequest).where(LeaveRequest.tenant_id == tid).limit(1))
            lr_sample = lr_row.scalar_one_or_none()
            wf_entity = lr_sample.id if lr_sample else (emps[0].id if emps else tid)
            wf_entity_type = "leave_request" if lr_sample else "employee"
            wt = WorkflowTemplate(
                tenant_id=tid,
                name="Leave approval (demo)",
                module="leave",
                steps_json=[{"step": 0, "name": "manager"}, {"step": 1, "name": "hr"}],
                conditions_json={},
            )
            session.add(wt)
            await session.flush()
            winst = WorkflowInstance(
                tenant_id=tid,
                template_id=wt.id,
                entity_type=wf_entity_type,
                entity_id=wf_entity,
                current_step=1,
                status="active",
                initiated_by=user.id,
                initiated_at=_utcnow(),
            )
            session.add(winst)
            await session.flush()
            session.add_all(
                [
                    WorkflowAction(
                        tenant_id=tid,
                        instance_id=winst.id,
                        step=0,
                        actor_id=user.id,
                        action="approve",
                        comments="Seeded workflow step",
                    ),
                    WorkflowAction(
                        tenant_id=tid,
                        instance_id=winst.id,
                        step=1,
                        actor_id=user.id,
                        action="pending",
                        comments=None,
                    ),
                ],
            )

        await session.commit()
        return {
            "tenant_id": str(tenant.id),
            "admin_user_id": str(user.id),
            "admin_email": user.email,
            "admin_name": user.name,
            "role": "platform_admin",
            "employees_seeded": len(all_emps),
        }


def main() -> None:
    out = asyncio.run(seed())
    print(out)


if __name__ == "__main__":
    main()
