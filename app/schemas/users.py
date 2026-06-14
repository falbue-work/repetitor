from fastapi_users import schemas
from sqlmodel import SQLModel, Field
from datetime import datetime


class UserRead(schemas.BaseUser[int]):
    role: str
    phone: str | None = None
    created_at: datetime


class UserCreate(schemas.BaseUserCreate):
    role: str = "user"
    phone: str | None = None


class UserUpdate(schemas.BaseUserUpdate):
    role: str | None = None
    phone: str | None = None


class UserUpdateMe(SQLModel):
    phone: str | None = None
