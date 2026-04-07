import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, func, select

from app.api.deps import DbSession, require_roles
from app.models import Department, GradeBand, JobCatalog, Location, OrgCollaboration, OrgPosition

router = APIRouter(prefix="/org", tags=["org"])


# Departments
class DepartmentCreate(BaseModel):
    name: str
    parent_id: uuid.UUID | None = None
    level: int = 0


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    parent_id: uuid.UUID | None
    level: int


@router.get("/departments")
async def list_departments(session: DbSession):
    result = await session.execute(select(Department))
    rows = result.scalars().all()
    return {"departments": [DepartmentOut.model_validate(r).model_dump(mode="json") for r in rows]}


@router.post("/departments", dependencies=[Depends(require_roles("tenant_admin"))])
async def create_department(request: Request, body: DepartmentCreate, session: DbSession):
    tid = request.state.tenant_id
    d = Department(
        tenant_id=tid,
        name=body.name,
        parent_id=body.parent_id,
        level=body.level,
    )
    session.add(d)
    await session.flush()
    return DepartmentOut.model_validate(d).model_dump(mode="json")


@router.delete("/departments/{department_id}", status_code=204)
async def delete_department(department_id: uuid.UUID, session: DbSession):
    result = await session.execute(select(Department).where(Department.id == department_id))
    d = result.scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Department not found")
    await session.delete(d)


# Locations
class LocationCreate(BaseModel):
    name: str
    address: str | None = None
    timezone: str = "UTC"
    country: str | None = None


@router.get("/locations")
async def list_locations(session: DbSession):
    result = await session.execute(select(Location))
    rows = result.scalars().all()
    return {"locations": [{"id": str(r.id), "name": r.name, "timezone": r.timezone} for r in rows]}


@router.post("/locations", dependencies=[Depends(require_roles("tenant_admin"))])
async def create_location(request: Request, body: LocationCreate, session: DbSession):
    tid = request.state.tenant_id
    loc = Location(
        tenant_id=tid,
        name=body.name,
        address=body.address,
        timezone=body.timezone,
        country=body.country,
    )
    session.add(loc)
    await session.flush()
    return {"id": str(loc.id), "name": loc.name}


# Jobs
class JobCreate(BaseModel):
    title: str
    family: str | None = None
    level: str | None = None
    grade: str | None = None
    salary_band_json: dict[str, Any] = Field(default_factory=dict)


@router.get("/jobs")
async def list_jobs(session: DbSession):
    result = await session.execute(select(JobCatalog))
    rows = result.scalars().all()
    return {"jobs": [{"id": str(r.id), "title": r.title, "grade": r.grade} for r in rows]}


@router.post("/jobs", dependencies=[Depends(require_roles("tenant_admin"))])
async def create_job(request: Request, body: JobCreate, session: DbSession):
    tid = request.state.tenant_id
    j = JobCatalog(
        tenant_id=tid,
        title=body.title,
        family=body.family,
        level=body.level,
        grade=body.grade,
        salary_band_json=body.salary_band_json,
    )
    session.add(j)
    await session.flush()
    return {"id": str(j.id), "title": j.title}


# Grade bands
class GradeBandCreate(BaseModel):
    code: str
    name: str
    min_ctc: float | None = None
    mid_ctc: float | None = None
    max_ctc: float | None = None
    config: dict[str, Any] = Field(default_factory=dict)


@router.get("/grade-bands")
async def list_grade_bands(session: DbSession):
    result = await session.execute(select(GradeBand))
    rows = result.scalars().all()
    return {
        "grade_bands": [
            {
                "id": str(r.id),
                "code": r.code,
                "name": r.name,
                "min_ctc": r.min_ctc,
                "max_ctc": r.max_ctc,
            }
            for r in rows
        ]
    }


@router.post("/grade-bands", dependencies=[Depends(require_roles("tenant_admin"))])
async def create_grade_band(request: Request, body: GradeBandCreate, session: DbSession):
    tid = request.state.tenant_id
    g = GradeBand(
        tenant_id=tid,
        code=body.code,
        name=body.name,
        min_ctc=body.min_ctc,
        mid_ctc=body.mid_ctc,
        max_ctc=body.max_ctc,
        config=body.config,
    )
    session.add(g)
    await session.flush()
    return {"id": str(g.id), "code": g.code}


# Org Positions
class OrgPositionCreate(BaseModel):
    title: str
    grade_level: int = Field(default=3, ge=1, le=5)
    department_id: uuid.UUID | None = None
    reports_to_id: uuid.UUID | None = None
    description: str | None = None


class OrgPositionUpdate(BaseModel):
    title: str | None = None
    grade_level: int | None = Field(default=None, ge=1, le=5)
    department_id: uuid.UUID | None = None
    reports_to_id: uuid.UUID | None = None
    description: str | None = None


class OrgPositionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    grade_level: int
    department_id: uuid.UUID | None
    reports_to_id: uuid.UUID | None
    description: str | None


@router.get("/positions")
async def list_positions(request: Request, session: DbSession):
    tid = request.state.tenant_id
    result = await session.execute(select(OrgPosition).where(OrgPosition.tenant_id == tid))
    rows = result.scalars().all()
    return {"positions": [OrgPositionOut.model_validate(r).model_dump(mode="json") for r in rows]}


@router.post("/positions")
async def create_position(request: Request, body: OrgPositionCreate, session: DbSession):
    tid = request.state.tenant_id
    if body.department_id is not None:
        drow = await session.execute(
            select(Department).where(Department.id == body.department_id, Department.tenant_id == tid),
        )
        if drow.scalar_one_or_none() is None:
            raise HTTPException(status_code=400, detail="Department not found in this tenant")
    if body.reports_to_id is not None:
        prow = await session.execute(
            select(OrgPosition).where(OrgPosition.id == body.reports_to_id, OrgPosition.tenant_id == tid),
        )
        if prow.scalar_one_or_none() is None:
            raise HTTPException(status_code=400, detail="Reports-to position not found in this tenant")
    p = OrgPosition(
        tenant_id=tid,
        title=body.title,
        grade_level=body.grade_level,
        department_id=body.department_id,
        reports_to_id=body.reports_to_id,
        description=body.description,
    )
    session.add(p)
    await session.flush()
    return OrgPositionOut.model_validate(p).model_dump(mode="json")


@router.put("/positions/{position_id}")
async def update_position(
    request: Request, position_id: uuid.UUID, body: OrgPositionUpdate, session: DbSession
):
    tid = request.state.tenant_id
    result = await session.execute(
        select(OrgPosition).where(OrgPosition.id == position_id, OrgPosition.tenant_id == tid),
    )
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=404, detail="Position not found")
    patch = body.model_dump(exclude_unset=True)
    if "title" in patch:
        p.title = patch["title"]
    if "grade_level" in patch:
        p.grade_level = patch["grade_level"]
    if "department_id" in patch:
        did = patch["department_id"]
        if did is not None:
            drow = await session.execute(select(Department).where(Department.id == did, Department.tenant_id == tid))
            if drow.scalar_one_or_none() is None:
                raise HTTPException(status_code=400, detail="Department not found in this tenant")
        p.department_id = did
    if "reports_to_id" in patch:
        rid = patch["reports_to_id"]
        if rid is not None:
            if rid == position_id:
                raise HTTPException(status_code=400, detail="A position cannot report to itself")
            prow = await session.execute(select(OrgPosition).where(OrgPosition.id == rid, OrgPosition.tenant_id == tid))
            if prow.scalar_one_or_none() is None:
                raise HTTPException(status_code=400, detail="Reports-to position not found in this tenant")
        p.reports_to_id = rid
    if "description" in patch:
        p.description = patch["description"]
    await session.flush()
    return OrgPositionOut.model_validate(p).model_dump(mode="json")


@router.delete("/positions/{position_id}", status_code=204)
async def delete_position(request: Request, position_id: uuid.UUID, session: DbSession):
    tid = request.state.tenant_id
    result = await session.execute(
        select(OrgPosition).where(OrgPosition.id == position_id, OrgPosition.tenant_id == tid),
    )
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=404, detail="Position not found")
    await session.delete(p)


# Org Collaborations
class OrgCollaborationCreate(BaseModel):
    from_position_id: uuid.UUID
    to_position_id: uuid.UUID


class OrgCollaborationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    from_position_id: uuid.UUID
    to_position_id: uuid.UUID


@router.get("/collaborations")
async def list_collaborations(request: Request, session: DbSession):
    tid = request.state.tenant_id
    result = await session.execute(select(OrgCollaboration).where(OrgCollaboration.tenant_id == tid))
    rows = result.scalars().all()
    return {"collaborations": [OrgCollaborationOut.model_validate(r).model_dump(mode="json") for r in rows]}


@router.post("/collaborations")
async def create_collaboration(request: Request, body: OrgCollaborationCreate, session: DbSession):
    tid = request.state.tenant_id
    n = await session.scalar(
        select(func.count()).select_from(OrgPosition).where(
            and_(
                OrgPosition.tenant_id == tid,
                OrgPosition.id.in_((body.from_position_id, body.to_position_id)),
            ),
        ),
    )
    if (n or 0) != 2:
        raise HTTPException(status_code=400, detail="Positions must belong to your tenant")
    c = OrgCollaboration(
        tenant_id=tid,
        from_position_id=body.from_position_id,
        to_position_id=body.to_position_id,
    )
    session.add(c)
    await session.flush()
    return OrgCollaborationOut.model_validate(c).model_dump(mode="json")


@router.delete("/collaborations/{collab_id}", status_code=204)
async def delete_collaboration(request: Request, collab_id: uuid.UUID, session: DbSession):
    tid = request.state.tenant_id
    result = await session.execute(
        select(OrgCollaboration).where(OrgCollaboration.id == collab_id, OrgCollaboration.tenant_id == tid),
    )
    c = result.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Collaboration not found")
    await session.delete(c)
