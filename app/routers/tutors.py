from fastapi_users.password import PasswordHelper
from sqlalchemy import or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.database import get_async_session
from app.models import (
    Categories,
    Cities,
    Grades,
    Schedules,
    TutorGrades,
    TutorRecommendation,
    Tutors,
    TutorServices,
    TutorSubjects,
    Users,
)
from app.schemas.media import MediaRead
from app.schemas.reactions import RecommendResponse
from app.schemas.tutors import (
    GradeRead,
    ScheduleRead,
    ServiceRead,
    TutorAdminUpdate,
    TutorBaseRead,
    TutorCreateSchema,
    TutorFullRead,
    TutorSubjectRead,
    TutorUpdateMe,
)
from app.schemas.users import UserRead
from app.services.auth import current_active_user, current_user_optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

router = APIRouter()
password_helper = PasswordHelper()

DEFAULT_CITY_ID = 1


# =========================================================
# DEPENDENCIES
# =========================================================


def get_admin(user: Users = Depends(current_active_user)) -> Users:
    if user.role != "admin":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Доступ только для администраторов"
        )
    return user


# =========================================================
# HELPERS
# =========================================================


async def _get_or_create_user(data: TutorCreateSchema, session: AsyncSession) -> Users:
    """
    Если пользователь с таким email уже есть — обновляем и возвращаем его.
    Если нет — создаём нового с role=tutor.
    """
    result = await session.execute(select(Users).where(Users.email == data.email))
    user = result.scalar_one_or_none()

    if user:
        user.first_name = data.first_name
        user.last_name = data.last_name
        user.patronymic = data.patronymic
        if data.phone:
            user.phone = data.phone
        if data.telegram:
            user.telegram_username = data.telegram
        if data.password:
            user.hashed_password = password_helper.hash(data.password)
        user.role = "tutor"
    else:
        user = Users(
            first_name=data.first_name,
            last_name=data.last_name,
            patronymic=data.patronymic,
            email=data.email,
            phone=data.phone,
            telegram_username=data.telegram,
            hashed_password=password_helper.hash(data.password),
            role="tutor",
            is_active=True,
            is_verified=False,
            is_superuser=False,
        )
        session.add(user)

    await session.flush()
    return user


def _build_tutor_full_read(tutor: Tutors) -> TutorFullRead:
    """Собирает TutorFullRead из уже загруженного объекта репетитора."""
    return TutorFullRead(
        **tutor.model_dump(),
        user=UserRead.model_validate(tutor.user),
        grades=[GradeRead.model_validate(item.grade) for item in tutor.grades],
        subjects=[
            TutorSubjectRead(
                category_id=subject.category.id,
                category_name=subject.category.name,
                base_price=subject.base_price,
                description=subject.description,
                is_active=subject.is_active,
                services=[ServiceRead.model_validate(s) for s in subject.services],
                schedules=[ScheduleRead.model_validate(s) for s in subject.schedules],
            )
            for subject in tutor.subjects
        ],
        media=[MediaRead.model_validate(m) for m in tutor.media],
    )


TUTOR_FULL_OPTIONS = [
    selectinload(Tutors.user),
    selectinload(Tutors.media),
    selectinload(Tutors.grades).selectinload(TutorGrades.grade),
    selectinload(Tutors.subjects).selectinload(TutorSubjects.category),
    selectinload(Tutors.subjects).selectinload(TutorSubjects.services),
    selectinload(Tutors.subjects)
    .selectinload(TutorSubjects.schedules)
    .selectinload(Schedules.booking),
]


# =========================================================
# ENDPOINTS
# =========================================================


@router.get(
    "/",
    response_model=list[TutorFullRead],
    summary="Поиск репетиторов",
)
async def search_tutors(
    city_id: int | None = Query(None, description="ID города"),
    category_id: int | None = Query(None, description="ID предмета"),
    grade_id: int | None = Query(None, description="ID класса"),
    query: str | None = Query(None, description="Поиск по ФИО"),
    limit: int = Query(
        20, ge=1, le=100, description="Количество репетиторов на странице"
    ),
    offset: int = Query(0, ge=0, description="Смещение для пагинации"),
    session: AsyncSession = Depends(get_async_session),
):
    stmt = select(Tutors).options(*TUTOR_FULL_OPTIONS)

    if city_id:
        stmt = stmt.where(Tutors.city_id == city_id)
    if category_id:
        stmt = stmt.join(TutorSubjects, Tutors.id == TutorSubjects.tutor_id).where(
            TutorSubjects.category_id == category_id
        )
    if grade_id:
        stmt = stmt.join(TutorGrades, Tutors.id == TutorGrades.tutor_id).where(
            TutorGrades.grade_id == grade_id
        )
    if query:
        stmt = stmt.join(Users, Tutors.user_id == Users.id).where(
            or_(
                Users.first_name.ilike(f"%{query}%"),
                Users.last_name.ilike(f"%{query}%"),
                Users.patronymic.ilike(f"%{query}%"),
            )
        )

    stmt = stmt.order_by(
        Tutors.is_online.desc(),
        Tutors.rating.desc(),
        Tutors.created_at.desc(),
    ).distinct()

    # Добавляем пагинацию
    stmt = stmt.offset(offset).limit(limit)

    result = await session.execute(stmt)
    tutors = result.unique().scalars().all()

    return [_build_tutor_full_read(tutor) for tutor in tutors]


@router.get(
    "/me",
    response_model=TutorFullRead,
    summary="Мой профиль репетитора",
)
async def get_my_tutor_profile(
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Доступ только для репетиторов")

    stmt = select(Tutors).where(Tutors.user_id == user.id).options(*TUTOR_FULL_OPTIONS)
    result = await session.execute(stmt)
    tutor = result.scalar_one_or_none()

    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Профиль репетитора не найден")

    return _build_tutor_full_read(tutor)


@router.patch(
    "/me",
    response_model=TutorBaseRead,
    summary="Обновление своего профиля",
)
async def update_my_tutor_profile(
    data: TutorUpdateMe,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Доступ только для репетиторов")

    result = await session.execute(select(Tutors).where(Tutors.user_id == user.id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Профиль репетитора не найден")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(tutor, field, value)

    session.add(tutor)
    await session.commit()
    await session.refresh(tutor)
    return tutor


@router.get(
    "/{tutor_id}",
    response_model=TutorFullRead,
    summary="Профиль репетитора",
)
async def get_tutor_profile(
    tutor_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    stmt = select(Tutors).where(Tutors.id == tutor_id).options(*TUTOR_FULL_OPTIONS)
    result = await session.execute(stmt)
    tutor = result.scalar_one_or_none()

    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Репетитор не найден")

    return _build_tutor_full_read(tutor)


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация репетитора",
    description=(
        "Создаёт профиль репетитора. "
        "Если пользователь с таким email уже существует — повышает его до tutor. "
        "Если нет — регистрирует нового пользователя."
    ),
)
async def create_tutor(
    data: TutorCreateSchema,
    session: AsyncSession = Depends(get_async_session),
):
    user = await _get_or_create_user(data, session)

    existing = await session.execute(select(Tutors).where(Tutors.user_id == user.id))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Профиль репетитора для этого пользователя уже существует",
        )

    city = await session.execute(select(Cities).where(Cities.id == DEFAULT_CITY_ID))
    if not city.scalar_one_or_none():
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Город по умолчанию не найден",
        )

    tutor = Tutors(
        user_id=user.id,
        city_id=DEFAULT_CITY_ID,
        about_text=data.about_text,
        experience=data.experience,
        status=data.status,
        education_place=data.education_place,
    )
    session.add(tutor)
    await session.flush()

    # Проверяем, что все переданные категории существуют
    category_ids = list(data.subjects.keys())
    if category_ids:
        cats_result = await session.execute(
            select(Categories).where(Categories.id.in_(category_ids))  # type: ignore
        )
        existing_cats: set[int] = {c.id for c in cats_result.scalars().all()}
        missing = set(category_ids) - existing_cats
        if missing:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"Категории не найдены: {sorted(missing)}",
            )

    # Собираем все нужные классы и создаём TutorGrades
    all_grade_names: set[str] = set()
    for subject_data in data.subjects.values():
        all_grade_names.update(subject_data.grades)

    if all_grade_names:
        grades_result = await session.execute(
            select(Grades).where(Grades.name.in_(all_grade_names))  # type: ignore
        )
        grades_map: dict[str, Grades] = {
            g.name: g for g in grades_result.scalars().all()
        }

        created_grade_ids: set[int] = set()
        for grade_name in all_grade_names:
            grade = grades_map.get(grade_name)
            if not grade:
                # Класс не найден в БД — создаём автоматически
                grade = Grades(name=grade_name)
                session.add(grade)
                await session.flush()
                grades_map[grade_name] = grade
            if grade.id not in created_grade_ids:
                session.add(TutorGrades(tutor_id=tutor.id, grade_id=grade.id))
                created_grade_ids.add(grade.id)

    # Создаём предметы и услуги
    for category_id, subject_data in data.subjects.items():
        tutor_subject = TutorSubjects(tutor_id=tutor.id, category_id=category_id)
        session.add(tutor_subject)
        await session.flush()

        for svc in subject_data.services:
            session.add(
                TutorServices(
                    tutor_subject_id=tutor_subject.id,
                    service_type=svc.service_type,
                    duration_minutes=svc.duration_minutes,
                    lessons_count=svc.lessons_count,
                    price=svc.price,
                )
            )

    await session.commit()
    return {"ok": True, "tutor_id": tutor.id, "user_id": user.id}


@router.put(
    "/{tutor_id}",
    response_model=TutorBaseRead,
    summary="Обновление профиля администратором",
)
async def admin_update_tutor(
    tutor_id: int,
    data: TutorAdminUpdate,
    _admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(select(Tutors).where(Tutors.id == tutor_id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Репетитор не найден")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(tutor, field, value)

    session.add(tutor)
    await session.commit()
    await session.refresh(tutor)
    return tutor


@router.delete(
    "/{tutor_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удаление профиля репетитора",
)
async def admin_delete_tutor(
    tutor_id: int,
    _admin: Users = Depends(get_admin),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(select(Tutors).where(Tutors.id == tutor_id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Репетитор не найден")

    await session.delete(tutor)
    await session.commit()


@router.post(
    "/{tutor_id}/recommend",
    response_model=RecommendResponse,
    summary="Рекомендация / снятие рекомендации",
    description=(
        "Переключает рекомендацию репетитора (кнопка \u00ab\u043f\u0430\u043b\u0435\u0446 \u0432\u0432\u0435\u0440\u0445\u00bb). "
        "Авторизованные пользователи идентифицируются по ID, "
        "гости — по IP-адресу."
    ),
)
async def toggle_tutor_recommend(
    tutor_id: int,
    request: Request,
    user: Users | None = Depends(current_user_optional),
    session: AsyncSession = Depends(get_async_session),
):
    tutor = await session.get(Tutors, tutor_id)
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Репетитор не найден")

    ip = request.client.host if request.client else "unknown"

    # Ищем существующую рекомендацию
    if user:
        stmt = select(TutorRecommendation).where(
            TutorRecommendation.tutor_id == tutor_id,
            TutorRecommendation.user_id == user.id,
        )
    else:
        stmt = select(TutorRecommendation).where(
            TutorRecommendation.tutor_id == tutor_id,
            TutorRecommendation.user_id.is_(None),  # type: ignore[union-attr]
            TutorRecommendation.ip_address == ip,
        )

    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        # Снимаем рекомендацию
        await session.delete(existing)
        tutor.recommendations_count = max(0, tutor.recommendations_count - 1)
        recommended = False
    else:
        # Добавляем рекомендацию
        session.add(
            TutorRecommendation(
                tutor_id=tutor_id,
                user_id=user.id if user else None,
                ip_address=None if user else ip,
            )
        )
        tutor.recommendations_count += 1
        recommended = True

    session.add(tutor)
    await session.commit()
    await session.refresh(tutor)

    return RecommendResponse(
        tutor_id=tutor_id,
        recommended=recommended,
        recommendations_count=tutor.recommendations_count,
    )
