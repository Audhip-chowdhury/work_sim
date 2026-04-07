import json
import logging
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


async def emit_webhook(event: str, payload: dict[str, Any]) -> None:
    settings = get_settings()
    body = {"event": event, **payload}
    url = settings.webhook_mock_url or ""
    if not url:
        logger.info("webhook (no URL): %s %s", event, json.dumps(payload)[:500])
        return
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(url, json=body)
    except Exception:
        logger.exception("webhook failed for %s", event)
