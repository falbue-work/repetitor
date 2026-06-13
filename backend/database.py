from sqlmodel import create_engine, SQLModel
import psycopg2
from urllib.parse import urlparse
from backend import config, log_setup

log = log_setup("DATABASE")


def ensure_database_exists():
    """Создает базу данных, если она не существует"""
    parsed = urlparse(config.DATABASE_URL)

    default_url = f"postgresql://{parsed.username}:{parsed.password}@{parsed.hostname}:{parsed.port}/postgres"

    try:
        conn = psycopg2.connect(default_url)
        conn.autocommit = True
        cursor = conn.cursor()

        cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = '{parsed.path[1:]}'")
        exists = cursor.fetchone()

        if not exists:
            log.debug(f"Создание базы данных {parsed.path[1:]}...")
            cursor.execute(f'CREATE DATABASE "{parsed.path[1:]}"')
            log.debug("База данных создана")

        cursor.close()
        conn.close()
    except Exception as e:
        log.error(f"Ошибка проверки/создания базы данных: {e}")
        raise


engine = create_engine(config.DATABASE_URL, echo=False, pool_pre_ping=True)


def create_db_and_tables():
    ensure_database_exists()  # Сначала создаем БД
    SQLModel.metadata.create_all(engine)  # Затем создаем таблицы


def get_session():
    from sqlmodel import Session

    with Session(engine) as session:
        yield session
