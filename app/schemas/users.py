from datetime import datetime

from fastapi_users import schemas
from sqlmodel import SQLModel


class UserRead(SQLModel):
    id: int
    email: str
    is_verified: bool
    role: str
    first_name: str | None = None
    last_name: str | None = None
    patronymic: str | None = None
    phone: str | None = None
    telegram_username: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class UserCreate(schemas.BaseUserCreate):
    first_name: str
    role: str = "user"
    phone: str | None = None


class UserUpdate(schemas.BaseUserUpdate):
    first_name: str | None = None
    role: str | None = None
    phone: str | None = None


class UserUpdateMe(SQLModel):
    first_name: str | None = None
    last_name: str | None = None
    patronymic: str | None = None
    phone: str | None = None
    telegram_username: str | None = None
