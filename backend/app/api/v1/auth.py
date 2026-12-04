import uuid

import jwt
from fastapi import APIRouter, Depends, Request, Response
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_csrf
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AuthenticationError
from app.core.security import create_csrf_token, decode_token
from app.schemas.auth import LoginRequest, RegisterRequest, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])
limiter = Limiter(key_func=get_remote_address)


def set_session_cookies(response: Response, access_token: str, refresh_token: str) -> str:
    settings = get_settings()
    csrf_token = create_csrf_token()
    common = {
        "domain": settings.auth_cookie_domain,
        "path": "/",
    }
    response.set_cookie(
        "access_token",
        access_token,
        httponly=True,
        secure=settings.access_token_cookie_secure,
        samesite="lax",
        max_age=settings.access_token_minutes * 60,
        **common,
    )
    response.set_cookie(
        "refresh_token",
        refresh_token,
        httponly=True,
        secure=settings.refresh_token_cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_days * 24 * 60 * 60,
        **common,
    )
    response.set_cookie(
        "csrf_token",
        csrf_token,
        httponly=False,
        secure=settings.csrf_cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_days * 24 * 60 * 60,
        **common,
    )
    return csrf_token


def clear_session_cookies(response: Response) -> None:
    settings = get_settings()
    for name in ("access_token", "refresh_token", "csrf_token"):
        response.delete_cookie(
            name,
            domain=settings.auth_cookie_domain,
            path="/",
        )


@router.post("/register")
@limiter.limit("5/minute")
async def register(
    request: Request,
    payload: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict:
    user = await AuthService(db).register(payload.email, payload.full_name, payload.password)
    access_token, refresh_token = await AuthService(db).issue_tokens(user)
    set_session_cookies(response, access_token, refresh_token)
    return {"id": str(user.id), "email": user.email, "full_name": user.full_name}


@router.post("/login")
@limiter.limit("10/minute")
async def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict:
    service = AuthService(db)
    user = await service.authenticate(payload.email, payload.password)
    access_token, refresh_token = await service.issue_tokens(user)
    set_session_cookies(response, access_token, refresh_token)
    return {"id": str(user.id), "email": user.email, "full_name": user.full_name}


@router.post("/refresh", dependencies=[Depends(verify_csrf)])
async def refresh(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise AuthenticationError()
    try:
        payload = decode_token(refresh_token)
        if payload["type"] != "refresh":
            raise AuthenticationError()
        user = await AuthService(db).users.get_by_id(uuid.UUID(payload["sub"]))
        if user is None:
            raise AuthenticationError()
        if payload["ver"] != user.token_version:
            raise AuthenticationError()
    except (jwt.PyJWTError, ValueError, KeyError):
        raise AuthenticationError()

    access_token, new_refresh_token = await AuthService(db).issue_tokens(user)
    set_session_cookies(response, access_token, new_refresh_token)
    return {"status": "refreshed"}


@router.post("/logout", dependencies=[Depends(verify_csrf)])
async def logout(
    response: Response,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await AuthService(db).logout(user)
    clear_session_cookies(response)
    return {"status": "logged_out"}


@router.get("/me")
async def me(user=Depends(get_current_user)) -> UserResponse:
    return UserResponse(id=str(user.id), email=user.email, full_name=user.full_name)
