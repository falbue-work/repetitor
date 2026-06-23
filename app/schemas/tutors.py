from pydantic import BaseModel, EmailStr, field_validator
from app.models import ExperienceEnum, TutorStatusEnum, ServiceTypeEnum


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

    subjects: dict[int, SubjectCreateSchema] = {}

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Пароль должен содержать не менее 6 символов")
        return v
