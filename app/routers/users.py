from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.database import get_session
from app.models import Users
from app.models import Tutors
from app.schemas.users import UserRead, UserUpdate, UserMeResponse, TutorProfileRead
from app.dependencies.auth import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserMeResponse)
def get_current_user_profile(
    user: Users = Depends(get_current_user), session: Session = Depends(get_session)
):
    statement = select(Tutors).where(Tutors.user_id == user.id)
    tutor_profile = session.exec(statement).first()

    return UserMeResponse(
        id=user.id,
        email=user.email,
        phone=user.phone,
        role=user.role,
        created_at=user.created_at,
        tutor_profile=TutorProfileRead.model_validate(tutor_profile)
        if tutor_profile
        else None,
    )


@router.patch("/me", response_model=UserRead)
def update_current_user_profile(
    user_update: UserUpdate,
    user: Users = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    Обновление базовых данных пользователя.
    """
    # model_dump(exclude_unset=True) вернет только те поля, которые были переданы в запросе
    update_data = user_update.model_dump(exclude_unset=True)

    if not update_data:
        return user  # Нечего обновлять

    for key, value in update_data.items():
        setattr(user, key, value)

    session.add(user)
    session.commit()
    session.refresh(user)

    return user


@router.get(
    "/me/bookings", response_model=list
)  # Здесь можно указать конкретную схему BookingRead
def get_user_bookings(
    user: Users = Depends(get_current_user), session: Session = Depends(get_session)
):
    """
    Получение списка записей текущего пользователя (как ученика).
    """
    from app.models import Bookings  # Импортируем внутри или сверху

    statement = select(Bookings).where(Bookings.student_id == user.id)
    bookings = session.exec(statement).all()

    # Здесь рекомендуется преобразовать результаты в Pydantic схему через model_validate
    return bookings
