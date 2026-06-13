from fastapi import FastAPI
from app.database import create_db_and_tables
from app.api import auth, tokens
from fastapi.middleware.cors import CORSMiddleware
from backend.utils import config

app = FastAPI(
    title="repetitor.my",
    description="Поиск репетиторов онлайн",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Ваш фронтенд или "*" для тестов
    allow_credentials=True,  # ВАЖНО: разрешить отправку куки!
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.lifespan("startup")
def on_startup():
    create_db_and_tables()


app.include_router(users.router, prefix="api/")
