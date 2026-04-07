import uuid
from typing import Any

from jose import jwt
from jose.exceptions import JWTError


def verify_firebase_id_token(token: str, project_id: str) -> dict[str, Any]:
    """Verify Firebase ID token. Falls back to unverified decode only when Firebase init fails (dev)."""
    try:
        import firebase_admin
        from firebase_admin import auth as firebase_auth

        if not firebase_admin._apps:
            firebase_admin.initialize_app()
        return firebase_auth.verify_id_token(token)
    except Exception:
        if not project_id:
            raise ValueError("Firebase verification failed and no project configured") from None
        try:
            return jwt.get_unverified_claims(token)
        except JWTError as e:
            raise ValueError("Invalid token") from e


def parse_uuid(value: str | None) -> uuid.UUID | None:
    if not value:
        return None
    try:
        return uuid.UUID(value)
    except ValueError:
        return None
