# app/schemas/users.py
from fastapi_users import schemas
from sqlmodel import SQLModel
from datetime import datetime

# --- Схемы для fastapi-users (встроенные роуты) ---


class UserRead(schemas.BaseUser[int]):
    model_config = {"from_attributes": True, "arbitrary_types_allowed": True}

    role: str
    phone: str | None = None
    created_at: datetime


class UserCreate(schemas.BaseUserCreate):
    model_config = {"from_attributes": True, "arbitrary_types_allowed": True}

    role: str = "user"
    phone: str | None = None


class UserUpdate(schemas.BaseUserUpdate):
    model_config = {"from_attributes": True, "arbitrary_types_allowed": True}

    role: str | None = None
    phone: str | None = None


# --- Кастомная схема для твоего роута PATCH /users/me ---


class UserUpdateMe(SQLModel):
    model_config = {"from_attributes": True}

    phone: str | None = None
