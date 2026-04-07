import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import Employee
from app.services.activity_service import record_activity

router = APIRouter(prefix="/employees", tags=["employees"])


class EmployeeCreate(BaseModel):
    employee_code: str
    user_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    job_id: uuid.UUID | None = None
    grade_band_id: uuid.UUID | None = None
    manager_id: uuid.UUID | None = None
    location_id: uuid.UUID | None = None
    status: str = "active"
    hire_date: str | None = None
    personal_info_json: dict[str, Any] = Field(default_factory=dict)


class EmployeeUpdate(BaseModel):
    department_id: uuid.UUID | None = None
    job_id: uuid.UUID | None = None
    grade_band_id: uuid.UUID | None = None
    manager_id: uuid.UUID | None = None
    location_id: uuid.UUID | None = None
    status: str | None = None
    personal_info_json: dict[str, Any] | None = None
    documents_json: list[Any] | None = None
    employment_history_json: list[Any] | None = None


@router.get("")
async def list_employees(session: DbSession):
    result = await session.execute(select(Employee))
    rows = result.scalars().all()
    return {
        "employees": [
            {
                "id": str(e.id),
                "employee_code": e.employee_code,
                "status": e.status,
                "department_id": str(e.department_id) if e.department_id else None,
                "job_id": str(e.job_id) if e.job_id else None,
                "user_id": str(e.user_id) if e.user_id else None,
            }
            for e in rows
        ]
    }


@router.get("/{employee_id}")
async def get_employee(employee_id: uuid.UUID, session: DbSession):
    result = await session.execute(select(Employee).where(Employee.id == employee_id))
    e = result.scalar_one_or_none()
    if not e:
        raise HTTPException(status_code=404)
    return {
        "id": str(e.id),
        "employee_code": e.employee_code,
        "user_id": str(e.user_id) if e.user_id else None,
        "department_id": str(e.department_id) if e.department_id else None,
        "job_id": str(e.job_id) if e.job_id else None,
        "grade_band_id": str(e.grade_band_id) if e.grade_band_id else None,
        "manager_id": str(e.manager_id) if e.manager_id else None,
        "location_id": str(e.location_id) if e.location_id else None,
        "status": e.status,
        "hire_date": e.hire_date.isoformat() if e.hire_date else None,
        "personal_info_json": e.personal_info_json,
        "documents_json": e.documents_json,
        "employment_history_json": e.employment_history_json,
    }


@router.post("")
async def create_employee(request: Request, body: EmployeeCreate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    from datetime import date

    hire = None
    if body.hire_date:
        hire = date.fromisoformat(body.hire_date)
    e = Employee(
        tenant_id=tid,
        employee_code=body.employee_code,
        user_id=body.user_id,
        department_id=body.department_id,
        job_id=body.job_id,
        grade_band_id=body.grade_band_id,
        manager_id=body.manager_id,
        location_id=body.location_id,
        status=body.status,
        hire_date=hire,
        personal_info_json=body.personal_info_json,
    )
    session.add(e)
    await session.flush()
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=getattr(request.state, "membership_role", None),
        module="employees",
        action_type="create",
        action_detail="employee_created",
        entity_type="employee",
        entity_id=e.id,
        started_at=None,
        score_kwargs={"required_fields_filled": 5, "required_fields_total": 5},
    )
    return {"id": str(e.id), "employee_code": e.employee_code}


@router.patch("/{employee_id}")
async def update_employee(request: Request, employee_id: uuid.UUID, body: EmployeeUpdate, session: DbSession):
    tid = request.state.tenant_id
    user = request.state.user
    result = await session.execute(select(Employee).where(Employee.id == employee_id))
    e = result.scalar_one_or_none()
    if not e:
        raise HTTPException(status_code=404)
    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(e, k, v)
    await session.flush()
    await record_activity(
        session,
        tenant_id=tid,
        user_id=user.id,
        role=getattr(request.state, "membership_role", None),
        module="employees",
        action_type="update",
        action_detail="employee_updated",
        entity_type="employee",
        entity_id=e.id,
        started_at=None,
    )
    return {"id": str(e.id)}
