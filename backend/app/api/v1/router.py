from fastapi import APIRouter

from app.api.v1 import (
    attendance,
    auth,
    compliance,
    employees,
    leave,
    lifecycle,
    notifications,
    org,
    recruitment,
    tenants,
    users,
    webhooks,
    workers,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(tenants.router)
api_router.include_router(users.router)
api_router.include_router(org.router)
api_router.include_router(employees.router)
api_router.include_router(lifecycle.router)
api_router.include_router(notifications.router)
api_router.include_router(recruitment.router)
api_router.include_router(leave.router)
api_router.include_router(attendance.router)
api_router.include_router(compliance.router)
api_router.include_router(webhooks.router)
api_router.include_router(workers.router)
