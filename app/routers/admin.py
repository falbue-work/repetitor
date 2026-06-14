from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Users
from app.schemas.users import UserRead
from app.services.auth import current_active_user
from app.database import get_async_session

router = APIRouter(prefix="/admin/users", tags=["admin"])


def current_active_admin(user: Users = Depends(current_active_user)):
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для выполнения этого действия",
        )
    return user


@router.get("/{user_id}", response_model=UserRead)
async def get_user_by_id(
    user_id: int,
    admin: Users = Depends(current_active_admin),
    session: AsyncSession = Depends(get_async_session),
):
    statement = select(Users).where(Users.id == user_id)
    result = await session.execute(statement)
    db_user = result.scalar_one_or_none()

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
    result = await session.execute(statement)

    return list(result.scalars().all())
