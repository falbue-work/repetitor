from datetime import date, datetime, time

from pydantic import BaseModel, EmailStr, field_validator
from sqlmodel import Field, SQLModel

from app.models import (
    ExperienceEnum,
    ScheduleStatusEnum,
    ServiceTypeEnum,
    TutorStatusEnum,
)
from app.schemas.media import MediaRead
from app.schemas.users import UserRead

# =========================================================
# CREATE SCHEMAS
# =========================================================


class ServiceCreateSchema(BaseModel):
    service_type: ServiceTypeEnum
    duration_minutes: int | None = None
    lessons_count: int | None = None
    price: float = 0


class SubjectCreateSchema(BaseModel):
    grades: list[str]
    services: list[ServiceCreateSchema]


class TutorCreateSchema(BaseModel):
    last_name: str
    first_name: str
    patronymic: str | None = None

    email: EmailStr
    phone: str | None = None
    telegram: str | None = None

    password: str

    experience: ExperienceEnum | None = None
    status: TutorStatusEnum | None = None

    education_place: str | None = None
    about_text: str | None = None

    # category_id -> subject data
    subjects: dict[int, SubjectCreateSchema] = {}

    @field_validator("password")
    @classmethod
    def password_min_length(cls, value: str) -> str:
        if len(value) < 6:
            raise ValueError("Пароль должен содержать не менее 6 символов")
        return value


# =========================================================
# UPDATE SCHEMAS
# =========================================================


class TutorUpdateMe(BaseModel):
    """Поля, которые репетитор может изменить сам."""

    about_text: str | None = None
    experience: ExperienceEnum | None = None
    status: TutorStatusEnum | None = None
    education_place: str | None = None
    city_id: int | None = None


class TutorAdminUpdate(BaseModel):
    """Поля, которые может изменить администратор."""

    about_text: str | None = None
    experience: ExperienceEnum | None = None
    status: TutorStatusEnum | None = None
    education_place: str | None = None
    city_id: int | None = None
    is_online: bool | None = None
    rating: float | None = None
    avatar_url: str | None = None


# =========================================================
# READ SCHEMAS
# =========================================================


class GradeRead(SQLModel):
    id: int
    name: str

    class Config:
        from_attributes = True


class ServiceRead(SQLModel):
    id: int
    service_type: ServiceTypeEnum
    duration_minutes: int | None = None
    lessons_count: int | None = None
    price: float

    class Config:
        from_attributes = True


class BookingRead(SQLModel):
    id: int
    student_id: int | None = None
    guest_name: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class ScheduleRead(SQLModel):
    id: int
    schedule_date: date
    start_time: time
    end_time: time
    status: ScheduleStatusEnum
    booking: BookingRead | None = None

    class Config:
        from_attributes = True


class TutorSubjectRead(SQLModel):
    category_id: int
    category_name: str

    base_price: float | None = None
    description: str | None = None
    is_active: bool = True

    services: list[ServiceRead] = Field(default_factory=list)
    schedules: list[ScheduleRead] = Field(default_factory=list)

    class Config:
        from_attributes = True


class TutorBaseRead(SQLModel):
    id: int
    user_id: int
    city_id: int

    about_text: str | None = None
    avatar_url: str | None = None

    is_online: bool = False
    rating: float = 0
    recommendations_count: int = 0

    experience: ExperienceEnum | None = None
    status: TutorStatusEnum | None = None
    education_place: str | None = None

    created_at: datetime

    class Config:
        from_attributes = True


class TutorFullRead(TutorBaseRead):
    user: UserRead

    grades: list[GradeRead] = Field(default_factory=list)
    subjects: list[TutorSubjectRead] = Field(default_factory=list)
    media: list[MediaRead] = Field(default_factory=list)
