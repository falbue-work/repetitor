from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import create_db_and_tables
from app.routers import (
    admin,
    schedules,
    tutors,
    users,
    bookings,
    categories,
    cities,
    fake_activity,
    media,
    qa,
)
from app.services.auth import fastapi_users, auth_backend
from app.schemas.users import UserRead, UserCreate, UserUpdate

app = FastAPI(
    title="repetitor.my",
    description="Поиск репетиторов онлайн",
    version="1.0.0",
)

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


app.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/api/auth/jwt",
    tags=["auth"],
)

app.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
    prefix="/api/auth",
    tags=["auth"],
)

app.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
    prefix="/api/users",
    tags=["Пользователи"],
)

app.include_router(users.router)
app.include_router(admin.router)
app.include_router(bookings.router)
app.include_router(categories.router)
app.include_router(cities.router)
app.include_router(fake_activity.router)
app.include_router(media.router)
app.include_router(qa.router)
app.include_router(schedules.router)
app.include_router(tutors.router)
