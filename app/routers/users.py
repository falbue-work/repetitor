from fastapi import APIRouter, Depends
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Users
from app.schemas.users import UserRead, UserUpdateMe
from app.services.auth import current_active_user
from app.database import get_async_session

router = APIRouter(prefix="/users", tags=["Пользователи"])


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
    statement = select(Users).where(Users.id == user.id)
    result = await session.execute(statement)
    return result.scalar_one()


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
