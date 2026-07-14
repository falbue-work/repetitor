from sqlmodel import SQLModel


class CityCreate(SQLModel):
    name: str
    subdomain: str
    address: str | None = None
    phone: str | None = None
    meta_data: dict | None = None
