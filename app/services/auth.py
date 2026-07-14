from fastapi_users import BaseUserManager, FastAPIUsers, IntegerIDMixin, schemas
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy,
)
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.models import Users
from app.utils import config
from fastapi import Depends, Request

ALLOWED_ROLES = {"user", "tutor"}
SECRET = config.SECRET_KEY


async def get_user_db(session: AsyncSession = Depends(get_async_session)):
    yield SQLAlchemyUserDatabase(session, Users)


class UserManager(IntegerIDMixin, BaseUserManager[Users, int]):
    reset_password_token_secret = "SUPER_SECRET_RESET_KEY_CHANGE_ME"
    verification_token_secret = "SUPER_SECRET_VERIFY_KEY_CHANGE_ME"

    async def on_after_register(self, user: Users, request: Request | None = None):
        print(f"Пользователь {user.id} успешно зарегистрирован.")

    async def create(
        self,
        user_create: schemas.BaseUserCreate,
        safe: bool = False,
        request: Request | None = None,
    ):
        if safe:
            current_role = getattr(user_create, "role", "user")

            if current_role not in ALLOWED_ROLES:
                setattr(user_create, "role", "user")

        return await super().create(user_create, safe=safe, request=request)


async def get_user_manager(user_db: SQLAlchemyUserDatabase = Depends(get_user_db)):
    yield UserManager(user_db)


def get_jwt_strategy() -> JWTStrategy:
    return JWTStrategy(secret=SECRET, lifetime_seconds=3600)


bearer_transport = BearerTransport(tokenUrl=f"{config.API_PREFIX}/auth/jwt/login")

auth_backend = AuthenticationBackend(
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy,
)

fastapi_users = FastAPIUsers[Users, int](get_user_manager, [auth_backend])
current_active_user = fastapi_users.current_user(active=True)
current_user_optional = fastapi_users.current_user(active=True, optional=True)
