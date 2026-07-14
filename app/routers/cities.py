from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Cities, Users
from app.database import get_async_session
from app.services.auth import current_active_user
from app.schemas.cities import CityCreate

router = APIRouter()


def get_admin(user: Users = Depends(current_active_user)):
    if user.role != "admin":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Доступ только для администраторов"
        )
    return user


@router.get("/", response_model=list[Cities], summary="Список городов")
async def get_cities(session: AsyncSession = Depends(get_async_session)):
    result = await session.execute(select(Cities).order_by(Cities.name))
    return list(result.scalars().all())


@router.get(
    "/{city_id}", response_model=Cities, summary="Получение данных нужного города"
)
async def get_city(city_id: int, session: AsyncSession = Depends(get_async_session)):
    result = await session.execute(select(Cities).where(Cities.id == city_id))
    city = result.scalar_one_or_none()
    if not city:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Город не найден")
    return city


@router.post(
    "/",
    response_model=Cities,
    status_code=status.HTTP_201_CREATED,
    summary="Создание города",
    description="Добавление города в базу данных. Только администратор",
)
async def create_city(
    city_data: CityCreate,
    admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    db_city = Cities.model_validate(city_data)
    try:
        session.add(db_city)
        await session.commit()
        await session.refresh(db_city)
        return city_data
    except Exception as e:
        await session.rollback()

        error_msg = str(e)
        if "ix_cities_subdomain" in error_msg or "subdomain" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Город с поддоменом '{city_data.subdomain}' уже существует",
            )
        elif "ix_cities_name" in error_msg or "name" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Город с именем '{city_data.name}' уже существует",
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Нарушение уникальности данных. Возможно, город с такими параметрами уже существует",
            )


@router.put(
    "/{city_id}", response_model=Cities, summary="Изменение данных выбранного города"
)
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


@router.delete(
    "/{city_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удаление города",
    description="Удаление города из базы. Только администратор",
)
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
