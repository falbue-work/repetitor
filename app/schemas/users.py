from datetime import datetime
from pydantic import BaseModel


class UserRead(BaseModel):
    id: int
    email: str | None = None
    phone: str | None = None
    role: str
    created_at: datetime


class UserUpdate(BaseModel):
    email: str | None = None
    phone: str | None = None


class TutorProfileRead(BaseModel):
    id: int
    fio: str
    about_text: str | None = None
    avatar_url: str | None = None
    is_online: bool
    rating: float


class UserMeResponse(UserRead):
    tutor_profile: TutorProfileRead | None = None
