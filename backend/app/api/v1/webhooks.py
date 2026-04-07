import logging
from typing import Any

from fastapi import APIRouter, Request

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

_log = logging.getLogger("worksim.mock_webhooks")
_received: list[dict[str, Any]] = []


@router.post("/mock")
async def mock_receiver(request: Request):
    body = await request.json()
    _log.info("mock webhook: %s", body)
    _received.append(body)
    return {"ok": True, "received_count": len(_received)}


@router.get("/mock/log")
async def mock_log():
    return {"events": _received[-100:]}
