from pathlib import Path

from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from scalar_fastapi import get_scalar_api_reference

from app.database import create_db_and_tables
from app.routers import (
    admin,
    bookings,
    categories,
    cities,
    fake_activity,
    media,
    qa,
    schedules,
    tutors,
    users,
)
from app.schemas.users import UserCreate, UserRead, UserUpdate
from app.services.auth import auth_backend, fastapi_users
from app.utils.config import config
from fastapi import FastAPI

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


app = FastAPI(
    title="repetitor.my",
    description="Поиск репетиторов онлайн",
    version="1.0.0",
    docs_url="/swagger",
    redoc_url=None,
)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    create_db_and_tables()


@app.get("/docs", include_in_schema=False)
async def scalar_html():
    return get_scalar_api_reference(
        openapi_url=app.openapi_url,
        title=app.title,
    )


app.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix=f"{config.API_PREFIX}/auth/jwt",
    tags=["auth"],
)

app.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),  # type: ignore
    prefix=f"{config.API_PREFIX}/auth",
    tags=["auth"],
)

app.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),  # type: ignore
    prefix=f"{config.API_PREFIX}/users",
    tags=["Пользователи"],
)

app.include_router(
    users.router, prefix=f"{config.API_PREFIX}/users", tags=["Пользователи"]
)
app.include_router(admin.router, prefix=f"{config.API_PREFIX}/admin", tags=["Админ"])
app.include_router(
    bookings.router, prefix=f"{config.API_PREFIX}/bookings", tags=["Бронирования"]
)
app.include_router(
    categories.router, prefix=f"{config.API_PREFIX}/categories", tags=["Категории"]
)
app.include_router(cities.router, prefix=f"{config.API_PREFIX}/cities", tags=["Города"])
app.include_router(
    fake_activity.router,
    prefix=f"{config.API_PREFIX}/fake-activity",
    tags=["Фейковая активность"],
)
app.include_router(media.router, prefix=f"{config.API_PREFIX}/media", tags=["Медиа"])
app.include_router(
    qa.router, prefix=f"{config.API_PREFIX}/qa", tags=["Вопросы и ответы"]
)
app.include_router(
    schedules.router, prefix=f"{config.API_PREFIX}/schedules", tags=["Расписания"]
)
app.include_router(
    tutors.router, prefix=f"{config.API_PREFIX}/tutors", tags=["Репетиторы"]
)
