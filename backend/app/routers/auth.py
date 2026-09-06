from fastapi import APIRouter, HTTPException, Response, status

from ..auth import COOKIE_MAX_AGE, COOKIE_NAME, create_session_token, verify_password
from ..config import settings
from ..schemas import LoginRequest, OkResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=OkResponse)
def login(payload: LoginRequest, response: Response):
    if not verify_password(payload.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid password")

    response.set_cookie(
        key=COOKIE_NAME,
        value=create_session_token(),
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return OkResponse()


@router.post("/logout", response_model=OkResponse)
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME)
    return OkResponse()
