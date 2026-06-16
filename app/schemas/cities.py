from fastapi_users import schemas
from sqlmodel import SQLModel
from datetime import datetime


class CityCreate(SQLModel):
    name: str
    subdomain: str
    address: str | None = None
    phone: str | None = None
    meta_data: dict | None = None
