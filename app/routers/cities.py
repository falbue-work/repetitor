from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Cities, Users
from app.database import get_async_session
from app.services.auth import current_active_user

router = APIRouter(prefix="/cities", tags=["cities"])


def get_admin(user: Users = Depends(current_active_user)):
    if user.role != "admin":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Доступ только для администраторов"
        )
    return user


@router.get("/", response_model=list[Cities])
async def get_cities(session: AsyncSession = Depends(get_async_session)):
    result = await session.execute(select(Cities).order_by(Cities.name))
    return list(result.scalars().all())


@router.get("/{city_id}", response_model=Cities)
async def get_city(city_id: int, session: AsyncSession = Depends(get_async_session)):
    result = await session.execute(select(Cities).where(Cities.id == city_id))
    city = result.scalar_one_or_none()
    if not city:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Город не найден")
    return city


@router.post("/", response_model=Cities, status_code=status.HTTP_201_CREATED)
async def create_city(
    city: Cities,
    admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    session.add(city)
    await session.commit()
    await session.refresh(city)
    return city


@router.patch("/{city_id}", response_model=Cities)
async def update_city(
    city_id: int,
    data: dict,
    admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(select(Cities).where(Cities.id == city_id))
    db_city = result.scalar_one_or_none()
    if not db_city:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Город не найден")
    for k, v in data.items():
        if hasattr(db_city, k):
            setattr(db_city, k, v)
    session.add(db_city)
    await session.commit()
    await session.refresh(db_city)
    return db_city


@router.delete("/{city_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_city(
    city_id: int,
    admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(select(Cities).where(Cities.id == city_id))
    db_city = result.scalar_one_or_none()
    if not db_city:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Город не найден")
    await session.delete(db_city)
    await session.commit()
