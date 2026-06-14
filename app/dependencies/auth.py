from fastapi import Depends, HTTPException, status, Header
from sqlmodel import Session
from app.database import get_session
from models import (
    Users,
)


async def get_current_user_id(
    x_user_id: int | None = Header(default=None, alias="X-User-Id"),
) -> int:
    """
    Получает ID пользователя из заголовка.
    В продакшене API Gateway должен проверять JWT и подставлять сюда X-User-Id.
    Если вы проверяете JWT прямо здесь, замените эту логику на decode_jwt(token).
    """
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Необходима аутентификация (отсутствует X-User-Id)",
        )
    return x_user_id


def get_current_user(
    session: Session = Depends(get_session), user_id: int = Depends(get_current_user_id)
) -> Users:
    user = session.get(Users, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден в базе данных",
        )
    return user
