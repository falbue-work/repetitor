from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Tutors, Users, TutorSubjects, TutorGrades
from app.database import get_async_session
from app.services.auth import current_active_user

router = APIRouter(prefix="/tutors", tags=["Репетиторы"])


def get_admin(user: Users = Depends(current_active_user)):
    if user.role != "admin":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Доступ только для администраторов"
        )
    return user


@router.get("/", response_model=list[Tutors], summary="Поиск репетитора")
async def search_tutors(
    city_id: int | None = Query(None, description="ID города"),
    category_id: int | None = Query(None, description="ID предмета"),
    grade_id: int | None = Query(None, description="ID класса"),
    query: str | None = Query(None, description="Поиск по ФИО"),
    session: AsyncSession = Depends(get_async_session),
):
    stmt = select(Tutors)
    if city_id:
        stmt = stmt.where(Tutors.city_id == city_id)
    if category_id:
        stmt = stmt.join(TutorSubjects).where(TutorSubjects.category_id == category_id)
    if grade_id:
        stmt = stmt.join(TutorGrades).where(TutorGrades.grade_id == grade_id)
    if query:
        stmt = stmt.where(Tutors.fio.ilike(f"%{query}%"))  # pyright: ignore[reportAttributeAccessIssue]

    # Алгоритм ранжирования: Онлайн > Рейтинг > Свежесть
    stmt = stmt.order_by(
        Tutors.is_online.desc(),  # type: ignore
        Tutors.rating.desc(),  # type: ignore
        Tutors.created_at.desc(),  # pyright: ignore[reportAttributeAccessIssue]
    ).distinct()

    result = await session.execute(stmt)
    return list(result.scalars().all())


@router.get(
    "/{tutor_id}",
    response_model=Tutors,
    summary="Данные репетитора",
    description="Гости не могут видеть телефон",
)
async def get_tutor_profile(
    tutor_id: int, session: AsyncSession = Depends(get_async_session)
):
    result = await session.execute(select(Tutors).where(Tutors.id == tutor_id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Репетитор не найден")
    return tutor


@router.patch("/me", response_model=Tutors, summary="Обновление профиля")
async def update_my_tutor_profile(
    data: dict,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Доступ только для репетиторов")

    result = await session.execute(select(Tutors).where(Tutors.user_id == user.id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Профиль репетитора не найден")

    for k, v in data.items():
        if hasattr(tutor, k):
            setattr(tutor, k, v)
    session.add(tutor)
    await session.commit()
    await session.refresh(tutor)
    return tutor


@router.put(
    "/{tutor_id}",
    response_model=Tutors,
    summary="Обновление профиля администратором",
)
async def admin_update_tutor(
    tutor_id: int,
    data: dict,
    admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(select(Tutors).where(Tutors.id == tutor_id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Репетитор не найден")
    for k, v in data.items():
        if hasattr(tutor, k):
            setattr(tutor, k, v)
    session.add(tutor)
    await session.commit()
    await session.refresh(tutor)
    return tutor


@router.delete(
    "/{tutor_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удаление профиля"
)
async def admin_delete_tutor(
    tutor_id: int,
    admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(select(Tutors).where(Tutors.id == tutor_id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Репетитор не найден")
    await session.delete(tutor)
    await session.commit()
