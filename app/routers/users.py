from fastapi import APIRouter, Depends
from sqlalchemy.orm import selectinload
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Users
from app.schemas.users import UserRead, UserUpdateMe
from app.services.auth import current_active_user
from app.database import get_async_session

router = APIRouter()


@router.get(
    "/me/full",
    response_model=UserRead,
    summary="Полные данные пользователя",
    description="Все доступные данные с таблицы пользователя",
)
async def get_my_full_profile(
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    # Добавляем загрузку связанных данных
    statement = (
        select(Users)
        .where(Users.id == user.id)
        .options(selectinload(Users.tutor_profile))
    )

    result = await session.execute(statement)
    db_user = result.scalar_one()

    return db_user


@router.patch(
    "/me",
    response_model=UserRead,
    summary="Данные пользователя",
    description="Упрощённый доступ к данным",
)
async def update_my_profile(
    user_update: UserUpdateMe,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    update_data = user_update.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(user, field, value)

    session.add(user)
    await session.commit()
    await session.refresh(user)

    return user
