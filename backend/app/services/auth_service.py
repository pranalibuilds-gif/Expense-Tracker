from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.repositories.user_repo import UserRepository


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.users = UserRepository(db)

    async def register(self, email: str, full_name: str, password: str):
        normalized_email = email.strip().lower()
        if await self.users.get_by_email(normalized_email):
            raise ConflictError("An account with this email already exists")

        user = await self.users.create(
            email=normalized_email,
            full_name=full_name.strip(),
            password_hash=hash_password(password),
        )
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def authenticate(self, email: str, password: str):
        user = await self.users.get_by_email(email.strip().lower())
        if user is None or not verify_password(password, user.password_hash):
            raise AuthenticationError()
        return user

    async def issue_tokens(self, user):
        return (
            create_access_token(str(user.id), user.token_version),
            create_refresh_token(str(user.id), user.token_version),
        )

    async def logout(self, user) -> None:
        await self.users.increment_token_version(user)
        await self.db.commit()
