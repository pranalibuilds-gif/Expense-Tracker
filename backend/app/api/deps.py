import hmac
import uuid
from typing import Annotated

import jwt
from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AuthenticationError
from app.core.security import decode_token
from app.repositories.user_repo import UserRepository


async def get_current_user(
    access_token: Annotated[str | None, Cookie()] = None,
    db: AsyncSession = Depends(get_db),
):
    if not access_token:
        raise AuthenticationError()
    try:
        payload = decode_token(access_token)
        if payload["type"] != "access":
            raise AuthenticationError()
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError):
        raise AuthenticationError()

    user = await UserRepository(db).get_by_id(user_id)
    if user is None or payload["ver"] != user.token_version:
        raise AuthenticationError()
    return user


def verify_csrf(
    request: Request,
    csrf_token: Annotated[str | None, Cookie()] = None,
    x_csrf_token: Annotated[str | None, Header()] = None,
) -> None:
    if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
        return
    if not csrf_token or not x_csrf_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed")
    if not hmac.compare_digest(csrf_token, x_csrf_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed")
