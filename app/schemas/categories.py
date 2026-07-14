from sqlmodel import SQLModel


class CategoriesCreate(SQLModel):
    slug: str
    name: str
    default_price: float = 0.0


class CategoriesRead(SQLModel):
    id: int
    slug: str
    name: str
    default_price: float
