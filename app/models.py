from datetime import date, datetime, time, timezone
from enum import Enum

from sqlalchemy import JSON, Boolean, String, UniqueConstraint
from sqlalchemy import Enum as SAEnum
from sqlmodel import Column, Field, Relationship, SQLModel


def utcnow() -> datetime:
    """Безопасная замена устаревшему datetime.utcnow()"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class MediaTypeEnum(str, Enum):
    photo = "photo"
    video = "video"


class ScheduleStatusEnum(str, Enum):
    free = "free"
    booked = "booked"
    blocked = "blocked"


class ActionTypeEnum(str, Enum):
    registered = "Записался"
    viewed_profile = "Посмотрел анкету"
    searching = "Ищет репетитора"
    browsing = "Просматривает предмет"


class ExperienceEnum(str, Enum):
    less_than_year = "less_than_year"
    one_three_years = "one_three_years"
    three_five_years = "three_five_years"
    five_ten_years = "five_ten_years"
    ten_plus_years = "ten_plus_years"


class TutorStatusEnum(str, Enum):
    student = "student"
    graduate = "graduate"
    school_teacher = "school_teacher"
    university_teacher = "university_teacher"
    private_specialist = "private_specialist"


class ServiceTypeEnum(str, Enum):
    lesson = "lesson"
    trial = "trial"
    oge_course = "oge_course"
    ege_course = "ege_course"


class Cities(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    subdomain: str = Field(unique=True, index=True)
    address: str | None = None
    phone: str | None = None
    meta_data: dict | None = Field(default=None, sa_column=Column(JSON))

    tutors: list["Tutors"] = Relationship(back_populates="city")
    fake_activities: list["FakeActivity"] = Relationship(back_populates="city")


class Categories(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    slug: str = Field(unique=True, index=True)
    name: str = Field(index=True)
    default_price: float = Field(default=0.0)

    meta_data: dict | None = Field(default=None, sa_column=Column(JSON))

    tutor_subjects: list["TutorSubjects"] = Relationship(back_populates="category")
    media_items: list["Media"] = Relationship(back_populates="subject")


class Grades(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    name: str = Field(unique=True)
    tutor_grades: list["TutorGrades"] = Relationship(back_populates="grade")


class Tutors(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="users.id", unique=True, index=True)
    city_id: int = Field(foreign_key="cities.id", index=True)

    about_text: str | None = None
    avatar_url: str | None = None
    is_online: bool = Field(default=False, index=True)
    rating: float = Field(default=0.0)
    created_at: datetime = Field(default_factory=utcnow)

    experience: ExperienceEnum | None = Field(
        default=None, sa_column=Column(SAEnum(ExperienceEnum))
    )

    status: TutorStatusEnum | None = Field(
        default=None, sa_column=Column(SAEnum(TutorStatusEnum))
    )

    education_place: str | None = None
    recommendations_count: int = Field(default=0)

    user: "Users" = Relationship(back_populates="tutor_profile")
    city: "Cities" = Relationship(back_populates="tutors")

    subjects: list["TutorSubjects"] = Relationship(
        back_populates="tutor",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )

    grades: list["TutorGrades"] = Relationship(back_populates="tutor")
    media: list["Media"] = Relationship(back_populates="tutor")
    qa_items: list["QAItems"] = Relationship(back_populates="tutor")
    recommendations: list["TutorRecommendation"] = Relationship(back_populates="tutor")


class Users(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    first_name: str | None = Field(default=None, max_length=255)
    last_name: str | None = Field(default=None, max_length=255, description="Фамилия")
    patronymic: str | None = Field(default=None, max_length=255, description="Отчество")
    email: str = Field(unique=True, index=True, nullable=False, max_length=320)
    hashed_password: str = Field(nullable=False, max_length=1024)
    is_active: bool = Field(default=True, sa_column=Column(Boolean, nullable=False))
    is_superuser: bool = Field(default=False, sa_column=Column(Boolean, nullable=False))
    is_verified: bool = Field(default=False, sa_column=Column(Boolean, nullable=False))
    role: str = Field(
        default="user", description="Для проверки прав доступа (user, tutor, admin)"
    )
    phone: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow)
    telegram_username: str | None = None
    tutor_profile: Tutors | None = Relationship(back_populates="user")
    bookings: list["Bookings"] = Relationship(back_populates="student")


class Bookings(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)

    schedule_id: int = Field(foreign_key="schedules.id", unique=True, index=True)

    student_id: int | None = Field(default=None, foreign_key="users.id", index=True)
    guest_name: str | None = Field(default=None, sa_column=Column(String(100)))

    created_at: datetime = Field(default_factory=utcnow)

    schedule: "Schedules" = Relationship(back_populates="booking")
    student: "Users" = Relationship(back_populates="bookings")


class Schedules(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)

    tutor_subject_id: int = Field(
        foreign_key="tutorsubjects.id", index=True, nullable=False
    )

    schedule_date: date = Field(index=True)
    start_time: time
    end_time: time

    status: ScheduleStatusEnum = Field(
        default=ScheduleStatusEnum.free,
        sa_column=Column(
            SAEnum(ScheduleStatusEnum, name="schedule_status_enum", native_enum=True),
            index=True,
        ),
    )

    tutor_subject: "TutorSubjects" = Relationship(back_populates="schedules")

    booking: "Bookings" = Relationship(
        back_populates="schedule",
        sa_relationship_kwargs={"uselist": False, "cascade": "all, delete-orphan"},
    )


class Media(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    tutor_id: int = Field(foreign_key="tutors.id", index=True)
    url: str = Field()
    type: MediaTypeEnum = Field(sa_column=Column(SAEnum(MediaTypeEnum)))
    title: str = Field(default="Материал")
    subject_id: int | None = Field(default=None, foreign_key="categories.id")
    published_at: datetime = Field(default_factory=utcnow, index=True)
    likes_count: int = Field(default=0)

    tutor: "Tutors" = Relationship(back_populates="media")
    subject: Categories | None = Relationship(back_populates="media_items")
    likes: list["MediaLike"] = Relationship(back_populates="media")


class TutorSubjects(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    tutor_id: int = Field(foreign_key="tutors.id", index=True)
    category_id: int = Field(foreign_key="categories.id", index=True)

    base_price: float | None = Field(default=None)
    description: str | None = None
    is_active: bool = Field(default=True)

    tutor: "Tutors" = Relationship(back_populates="subjects")
    category: "Categories" = Relationship(back_populates="tutor_subjects")

    services: list["TutorServices"] = Relationship(back_populates="tutor_subject")

    schedules: list["Schedules"] = Relationship(
        back_populates="tutor_subject",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class TutorGrades(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    tutor_id: int = Field(foreign_key="tutors.id", index=True)
    grade_id: int = Field(foreign_key="grades.id", index=True)

    tutor: "Tutors" = Relationship(back_populates="grades")
    grade: Grades = Relationship(back_populates="tutor_grades")


class QAItems(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    tutor_id: int = Field(foreign_key="tutors.id", index=True)
    category_id: int | None = Field(default=None, foreign_key="categories.id")

    question_text: str = Field()
    answer_text: str | None = None

    question_published_at: datetime = Field(default_factory=utcnow)
    answer_published_at: datetime | None = None

    tutor: "Tutors" = Relationship(back_populates="qa_items")


class FakeActivity(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    city_id: int = Field(foreign_key="cities.id", index=True)
    action_type: ActionTypeEnum = Field(sa_column=Column(SAEnum(ActionTypeEnum)))
    generated_name: str = Field()
    created_at: datetime = Field(default_factory=utcnow, index=True)

    city: Cities = Relationship(back_populates="fake_activities")


class TutorServices(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    tutor_subject_id: int = Field(foreign_key="tutorsubjects.id", index=True)
    service_type: ServiceTypeEnum = Field(sa_column=Column(SAEnum(ServiceTypeEnum)))
    duration_minutes: int | None = None
    lessons_count: int | None = None
    price: float = Field(default=0)
    tutor_subject: "TutorSubjects" = Relationship(back_populates="services")


class MediaLike(SQLModel, table=True):
    """
    Лайк на медиа-материал репетитора.
    Для авторизованных — уникальность по (media_id, user_id).
    Для гостей — уникальность по (media_id, ip_address) проверяется на уровне приложения.
    """

    __table_args__ = (
        UniqueConstraint("media_id", "user_id", name="uq_medialike_user"),
    )

    id: int = Field(default=None, primary_key=True)
    media_id: int = Field(foreign_key="media.id", index=True)
    user_id: int | None = Field(default=None, foreign_key="users.id", index=True)
    ip_address: str | None = Field(default=None, sa_column=Column(String(45)))
    created_at: datetime = Field(default_factory=utcnow)

    media: "Media" = Relationship(back_populates="likes")


class TutorRecommendation(SQLModel, table=True):
    """
    Рекомендация репетитора (кнопка «палец вверх»).
    Для авторизованных — уникальность по (tutor_id, user_id).
    Для гостей — уникальность по (tutor_id, ip_address) проверяется на уровне приложения.
    """

    __table_args__ = (UniqueConstraint("tutor_id", "user_id", name="uq_tutorrec_user"),)

    id: int = Field(default=None, primary_key=True)
    tutor_id: int = Field(foreign_key="tutors.id", index=True)
    user_id: int | None = Field(default=None, foreign_key="users.id", index=True)
    ip_address: str | None = Field(default=None, sa_column=Column(String(45)))
    created_at: datetime = Field(default_factory=utcnow)

    tutor: "Tutors" = Relationship(back_populates="recommendations")
