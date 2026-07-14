from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.database import get_async_session
from app.models import Users
from app.schemas.users import UserRead, UserUpdateMe
from app.services.auth import current_active_user
from fastapi import APIRouter, Depends

router = APIRouter()


@router.get(
    "/me/full",
    response_model=UserRead,
    summary="Полный профиль пользователя",
    description="Данные пользователя вместе со связанным профилем репетитора (если есть).",
)
async def get_my_full_profile(
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    stmt = (
        select(Users)
        .where(Users.id == user.id)
        .options(selectinload(Users.tutor_profile))
    )
    result = await session.execute(stmt)
    return result.scalar_one()


@router.patch(
    "/me",
    response_model=UserRead,
    summary="Обновление своих данных",
    description="Обновляет личные данные текущего пользователя.",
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
