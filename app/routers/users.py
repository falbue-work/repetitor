# app/routers/users.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Users
from app.schemas.users import UserRead, UserUpdateMe
from app.services.auth import current_active_user
from app.database import get_async_session

router = APIRouter(prefix="/users", tags=["users"])


def current_active_admin(user: Users = Depends(current_active_user)):
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для выполнения этого действия",
        )
    return user


@router.get("/me/full", response_model=UserRead)
async def get_my_full_profile(
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    statement = select(Users).where(Users.id == user.id)
    result = await session.execute(statement)  # Используем execute вместо exec
    full_user = result.scalar_one()  # Используем scalar_one вместо one
    return full_user


@router.patch("/me", response_model=UserRead)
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


@router.get("/{user_id}", response_model=UserRead)
async def get_user_by_id(
    user_id: int,
    admin: Users = Depends(current_active_admin),
    session: AsyncSession = Depends(get_async_session),
):
    statement = select(Users).where(Users.id == user_id)
    result = await session.execute(statement)  # Используем execute
    db_user = result.scalar_one_or_none()  # Используем scalar_one_or_none вместо first

    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )

    return db_user


@router.get("/", response_model=list[UserRead])
async def get_all_users(
    skip: int = 0,
    limit: int = 100,
    admin: Users = Depends(current_active_admin),
    session: AsyncSession = Depends(get_async_session),
):
    statement = select(Users).offset(skip).limit(limit)
    result = await session.execute(statement)  # Используем execute
    users = result.scalars().all()  # Используем scalars().all() вместо all

    return users
