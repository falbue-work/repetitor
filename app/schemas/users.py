from fastapi_users import schemas
from sqlmodel import SQLModel
from datetime import datetime


class UserRead(schemas.BaseUser[int]):
    role: str
    phone: str | None = None
    created_at: datetime


class UserCreate(schemas.BaseUserCreate):
    first_name: str
    last_name: str
    patronymic: str | None = None
    role: str = "user"
    phone: str | None = None


class UserUpdate(schemas.BaseUserUpdate):
    role: str | None = None
    phone: str | None = None


class UserUpdateMe(SQLModel):
    first_name: str
    last_name: str
    patronymic: str | None = None
    phone: str | None = None
