from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Categories, Users
from app.database import get_async_session
from app.schemas.categories import CategoriesCreate, CategoriesRead
from app.services.auth import current_active_user

router = APIRouter()


def get_admin(user: Users = Depends(current_active_user)):
    if user.role != "admin":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Доступ только для администраторов"
        )
    return user


@router.get("/", response_model=list[Categories])
async def get_categories(session: AsyncSession = Depends(get_async_session)):
    result = await session.execute(select(Categories).order_by(Categories.name))
    return list(result.scalars().all())


@router.get("/{slug}", response_model=Categories)
async def get_category_by_slug(
    slug: str, session: AsyncSession = Depends(get_async_session)
):
    result = await session.execute(select(Categories).where(Categories.slug == slug))
    cat = result.scalar_one_or_none()
    if not cat:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Категория не найдена")
    return cat


@router.post("/", response_model=CategoriesRead, status_code=status.HTTP_201_CREATED)
async def create_category(
    category: CategoriesCreate,
    admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    db_category = Categories(
        slug=category.slug,
        name=category.name,
        default_price=category.default_price,
    )

    session.add(db_category)
    await session.commit()
    await session.refresh(db_category)
    return db_category


@router.patch("/{category_id}", response_model=Categories)
async def update_category(
    category_id: int,
    data: dict,
    admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(
        select(Categories).where(Categories.id == category_id)
    )
    db_cat = result.scalar_one_or_none()
    if not db_cat:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Категория не найдена")
    for k, v in data.items():
        if hasattr(db_cat, k):
            setattr(db_cat, k, v)
    session.add(db_cat)
    await session.commit()
    await session.refresh(db_cat)
    return db_cat


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: int,
    admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(
        select(Categories).where(Categories.id == category_id)
    )
    db_cat = result.scalar_one_or_none()
    if not db_cat:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Категория не найдена")
    await session.delete(db_cat)
    await session.commit()
