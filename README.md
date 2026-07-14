# repetitor
Поиск репетиторов онлайн

uvicorn app.main:app --reload

alembic init alembic
alembic revision --autogenerate -m "Описание"
alembic upgrade head
alembic current — показать текущую версию миграции в БД.
alembic history — показать историю миграций.
alembic downgrade -1