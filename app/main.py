from __future__ import annotations

import random
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Iterable

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

CYRILLIC_QUESTION_REGEX = re.compile(r"^[а-яА-ЯёЁ\s.,!?;:()\-«»\"'…]+$")

RESERVED_ROUTES = {"admin", "tutor-dashboard", "qa"}


@dataclass(frozen=True)
class Tutor:
    id: int
    city: str
    fio: str
    is_online: bool
    daily_requests: int
    rating: int
    last_material_at: datetime
    created_at: datetime
    phone: str | None = None
    telegram: str | None = None


@dataclass(frozen=True)
class City:
    code: str
    name: str
    address: str
    phone: str


CITIES = {
    "repetitor.my": City(code="msk", name="Москва", address="Москва, ул. Тверская, 1", phone="+7 (495) 000-00-00"),
    "spb.repetitor.my": City(code="spb", name="Санкт-Петербург", address="Санкт-Петербург, Невский пр., 1", phone="+7 (812) 000-00-00"),
}

TUTORS = [
    Tutor(
        id=1847,
        city="msk",
        fio="Иванов Иван Иванович",
        is_online=True,
        daily_requests=6,
        rating=130,
        last_material_at=datetime(2026, 6, 12, 10, 0, tzinfo=UTC),
        created_at=datetime(2026, 6, 10, 10, 0, tzinfo=UTC),
        phone=None,
        telegram=None,
    ),
    Tutor(
        id=1848,
        city="msk",
        fio="Петров Петр Петрович",
        is_online=False,
        daily_requests=10,
        rating=200,
        last_material_at=datetime(2026, 6, 13, 11, 0, tzinfo=UTC),
        created_at=datetime(2026, 6, 13, 10, 0, tzinfo=UTC),
        phone="+79990000000",
        telegram="@petrov",
    ),
]

app = FastAPI(title="repetitor.my")


class QuestionPayload(BaseModel):
    question_text: str = Field(min_length=1)


def resolve_city(host: str | None) -> City:
    if not host:
        return CITIES["repetitor.my"]
    normalized_host = host.split(":", 1)[0].lower()
    return CITIES.get(normalized_host, CITIES["repetitor.my"])


def rank_tutors(tutors: Iterable[Tutor]) -> list[Tutor]:
    return sorted(
        tutors,
        key=lambda item: (
            not item.is_online,
            -item.daily_requests,
            -item.rating,
            -item.last_material_at.timestamp(),
        ),
    )


def newest_tutors(tutors: Iterable[Tutor]) -> list[Tutor]:
    return sorted(tutors, key=lambda item: -item.created_at.timestamp())


def required_slot_cells(duration_minutes: int) -> int:
    duration_to_cells = {60: 2, 90: 3}
    try:
        return duration_to_cells[duration_minutes]
    except KeyError as exc:
        raise ValueError("Поддерживается только длительность 60 или 90 минут") from exc


def generate_guest_name() -> str:
    return f"Гость{random.randint(10000, 99999)}"


def is_cyrillic_question(text: str) -> bool:
    return bool(CYRILLIC_QUESTION_REGEX.fullmatch(text.strip()))


def tutor_count_word(count: int) -> str:
    last_two = count % 100
    last_one = count % 10
    if 11 <= last_two <= 14:
        return "репетиторов"
    if last_one == 1:
        return "репетитор"
    if 2 <= last_one <= 4:
        return "репетитора"
    return "репетиторов"


@app.get("/")
def get_home(host: str | None = Header(default=None)) -> dict:
    city = resolve_city(host)
    city_tutors = [t for t in TUTORS if t.city == city.code]
    return {
        "city": {"name": city.name, "address": city.address, "phone": city.phone},
        "tutors": [
            {"id": tutor.id, "fio": tutor.fio, "created_at": tutor.created_at.isoformat()}
            for tutor in newest_tutors(city_tutors)
        ],
    }


@app.get("/tutor-dashboard")
def get_tutor_dashboard() -> dict:
    return {"status": "ok", "message": "Личный кабинет репетитора"}


@app.get("/admin")
def get_admin_dashboard() -> dict:
    return {"status": "ok", "message": "Админ-панель"}


@app.get("/tut-{tutor_id}")
def get_tutor_profile(tutor_id: int) -> dict:
    tutor = next((item for item in TUTORS if item.id == tutor_id), None)
    if tutor is None:
        raise HTTPException(status_code=404, detail="Репетитор не найден")

    phone = tutor.phone or "Неизвестно"
    telegram = tutor.telegram or "Неизвестно"

    return {
        "id": tutor.id,
        "fio": tutor.fio,
        "contacts": {
            "phone": phone,
            "phone_blurred": tutor.phone is None,
            "telegram": telegram,
            "telegram_blurred": tutor.telegram is None,
        },
    }


@app.post("/qa/validate-question")
def validate_question(payload: QuestionPayload) -> dict:
    if not is_cyrillic_question(payload.question_text):
        raise HTTPException(status_code=422, detail="Вопрос должен содержать только кириллицу")
    return {"valid": True}


@app.get("/{subject_slug}")
def get_category(subject_slug: str, host: str | None = Header(default=None)) -> dict:
    if subject_slug in RESERVED_ROUTES:
        raise HTTPException(status_code=404, detail="Не найдено")

    city = resolve_city(host)
    city_tutors = [t for t in TUTORS if t.city == city.code]
    ranked = rank_tutors(city_tutors)
    return {
        "subject": subject_slug,
        "city": city.name,
        "seo_title": f"+{len(ranked)} {tutor_count_word(len(ranked))} по {subject_slug.capitalize()} в {city.name} онлайн. Подготовка к ОГЭ/ЕГЭ",
        "tutors": [
            {
                "id": tutor.id,
                "fio": tutor.fio,
                "is_online": tutor.is_online,
                "daily_requests": tutor.daily_requests,
                "rating": tutor.rating,
            }
            for tutor in ranked
        ],
    }


@app.get("/{subject_slug}/class-{grade}")
def get_subcategory(subject_slug: str, grade: int, host: str | None = Header(default=None)) -> dict:
    return {
        "subject": subject_slug,
        "grade": grade,
        "category": get_category(subject_slug, host),
    }
