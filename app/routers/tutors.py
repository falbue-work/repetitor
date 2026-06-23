from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi_users.password import PasswordHelper
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import (
    Cities,
    Grades,
    TutorServices,
    Tutors,
    Users,
    TutorSubjects,
    TutorGrades,
    Categories,
)
from app.database import get_async_session
from app.schemas.tutors import TutorCreateSchema
from app.services.auth import current_active_user

router = APIRouter()
password_helper = PasswordHelper()

DEFAULT_CITY_ID = 1


def get_admin(user: Users = Depends(current_active_user)):
    if user.role != "admin":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Доступ только для администраторов"
        )
    return user


async def _get_or_create_user(data: TutorCreateSchema, session: AsyncSession) -> Users:
    """
    Если пользователь с таким email уже есть — возвращаем его.
    Если нет — создаём нового с role=tutor.
    """
    result = await session.execute(select(Users).where(Users.email == data.email))
    user = result.scalar_one_or_none()

    if user:
        # Обновляем данные и повышаем роль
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


@router.post(
    "/create",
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
    # 1. Создаём или обновляем пользователя
    user = await _get_or_create_user(data, session)

    # 2. Проверяем, нет ли уже профиля репетитора у этого пользователя
    existing_tutor = await session.execute(
        select(Tutors).where(Tutors.user_id == user.id)
    )
    if existing_tutor.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Профиль репетитора для этого пользователя уже существует",
        )

    # 3. Берём дефолтный город (в будущем можно передавать city_id в запросе)
    city = await session.execute(select(Cities).where(Cities.id == DEFAULT_CITY_ID))
    if not city.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Город по умолчанию не найден",
        )

    # 4. Создаём профиль репетитора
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

    # 5. Проверяем что category_id существуют
    category_ids = list(data.subjects.keys())
    if category_ids:
        cats_result = await session.execute(
            select(Categories).where(Categories.id.in_(category_ids))  # type: ignore
        )
        existing_cats: set[int] = {c.id for c in cats_result.scalars().all()}
        missing = set(category_ids) - existing_cats
        if missing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Категории не найдены: {sorted(missing)}",
            )

    # 6. Собираем все уникальные названия классов и загружаем из БД
    all_grade_names: set[str] = set()
    for subject_data in data.subjects.values():
        all_grade_names.update(subject_data.grades)

    grades_map: dict[str, Grades] = {}
    if all_grade_names:
        grades_result = await session.execute(
            select(Grades).where(Grades.name.in_(all_grade_names))  # type: ignore
        )
        grades_map = {g.name: g for g in grades_result.scalars().all()}

    # 7. TutorGrades — дедуплицировано по всем предметам
    created_grade_ids: set[int] = set()
    for grade_name in all_grade_names:
        grade = grades_map.get(grade_name)
        if not grade or grade.id in created_grade_ids:
            continue
        session.add(TutorGrades(tutor_id=tutor.id, grade_id=grade.id))
        created_grade_ids.add(grade.id)

    # 8. TutorSubjects + TutorServices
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
