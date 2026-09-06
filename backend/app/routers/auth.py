from fastapi import APIRouter, HTTPException, Response, status

from ..auth import COOKIE_MAX_AGE, COOKIE_NAME, create_session_token, verify_password
from ..config import settings
from ..schemas import LoginRequest, LoginResponse, OkResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, response: Response):
    if not verify_password(payload.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid password")

    token = create_session_token()
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    # The token is also returned in the body for server-to-server callers
    # (e.g. the SvelteKit BFF, which forwards it as its own cookie) that
    # can't rely on a browser cookie jar.
    return LoginResponse(token=token)


@router.post("/logout", response_model=OkResponse)
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME)
    return OkResponse()
