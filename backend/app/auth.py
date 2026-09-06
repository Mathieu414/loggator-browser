"""Single-shared-password session auth (no user accounts).

A correct password gets a signed, expiring cookie. The signature is
verified on every request that requires auth - there's no server-side
session store, the cookie itself is the session.
"""

import secrets

from fastapi import Cookie, HTTPException, status
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from .config import settings

COOKIE_NAME = "loggator_session"
COOKIE_MAX_AGE = 60 * 60 * 24 * 7  # 7 days

# Falls back to a random per-process secret if none is configured, so
# sessions still work locally without extra setup (they just reset on
# every restart). Set SESSION_SECRET for anything longer-lived.
_serializer = URLSafeTimedSerializer(settings.session_secret or secrets.token_hex(32))


def verify_password(password: str) -> bool:
    return bool(settings.app_password) and secrets.compare_digest(password, settings.app_password)


def create_session_token() -> str:
    return _serializer.dumps({"authenticated": True})


def verify_session_token(token: str) -> bool:
    try:
        _serializer.loads(token, max_age=COOKIE_MAX_AGE)
        return True
    except (BadSignature, SignatureExpired):
        return False


def require_auth(session: str | None = Cookie(default=None, alias=COOKIE_NAME)) -> None:
    if not session or not verify_session_token(session):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
