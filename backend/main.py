"""
Run the API from the `backend/` directory:

    python main.py

Uses uvicorn with reload. For production use:

    uvicorn app.main:app --host 0.0.0.0 --port 8080
"""
from __future__ import annotations

import os

import uvicorn

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=port,
        reload=os.environ.get("DEV_RELOAD", "1") not in ("0", "false", "False"),
    )
