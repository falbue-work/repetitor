# app/services/auth.py
from fastapi import Depends, Request
from fastapi_users import BaseUserManager, IntegerIDMixin, FastAPIUsers
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Users
from app.database import get_async_session


# Зависимость для получения базы данных пользователей
async def get_user_db(session: AsyncSession = Depends(get_async_session)):
    yield SQLAlchemyUserDatabase(session, Users)


# Менеджер пользователей
class UserManager(IntegerIDMixin, BaseUserManager[Users, int]):
    reset_password_token_secret = "SUPER_SECRET_RESET_KEY_CHANGE_ME"
    verification_token_secret = "SUPER_SECRET_VERIFY_KEY_CHANGE_ME"

    async def on_after_register(self, user: Users, request: Request | None = None):
        print(f"Пользователь {user.id} успешно зарегистрирован.")


# Зависимость для получения менеджера
async def get_user_manager(user_db: SQLAlchemyUserDatabase = Depends(get_user_db)):
    yield UserManager(user_db)


# Настройка аутентификации
SECRET = "YOUR_JWT_SECRET_KEY_CHANGE_ME"


def get_jwt_strategy() -> JWTStrategy:
    return JWTStrategy(secret=SECRET, lifetime_seconds=3600)


bearer_transport = BearerTransport(tokenUrl="auth/jwt/login")

auth_backend = AuthenticationBackend(
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy,
)

# Инициализация FastAPI Users
fastapi_users = FastAPIUsers[Users, int](get_user_manager, [auth_backend])

current_active_user = fastapi_users.current_user(active=True)
