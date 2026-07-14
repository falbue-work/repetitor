from datetime import datetime

from pydantic import BaseModel
from sqlmodel import SQLModel

from app.models import MediaTypeEnum


class MediaCreate(BaseModel):
    url: str
    title: str = "Материал"
    type: MediaTypeEnum
    subject_id: int | None = None


class MediaRead(SQLModel):
    id: int
    tutor_id: int
    url: str
    type: MediaTypeEnum
    title: str
    subject_id: int | None = None
    published_at: datetime
    likes_count: int = 0

    class Config:
        from_attributes = True
