from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi_users.password import PasswordHelper
from sqlalchemy.orm import selectinload, joinedload
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import (
    Cities,
    Grades,
    Schedules,
    TutorServices,
    Tutors,
    Users,
    TutorSubjects,
    TutorGrades,
    Categories,
)
from app.database import get_async_session
from app.schemas.tutors import (
    GradeRead,
    ScheduleRead,
    ServiceRead,
    TutorCreateSchema,
    TutorFullRead,
    TutorSubjectRead,
)
from app.schemas.users import UserRead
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


@router.get(
    "/me",
    response_model=TutorFullRead,
    summary="Мой профиль",
)
async def get_my_tutor_profile(
    user=Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ только для репетиторов",
        )

    stmt = (
        select(Tutors)
        .where(Tutors.user_id == user.id)
        .options(
            selectinload(Tutors.grades).selectinload(TutorGrades.grade),
            selectinload(Tutors.subjects).selectinload(TutorSubjects.category),
            selectinload(Tutors.subjects).selectinload(TutorSubjects.services),
            selectinload(Tutors.subjects)
            .selectinload(TutorSubjects.schedules)
            .selectinload(Schedules.booking),
        )
    )

    result = await session.execute(stmt)
    tutor = result.scalar_one_or_none()

    if not tutor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Профиль репетитора не найден",
        )

    return TutorFullRead(
        **tutor.model_dump(),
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
    )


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
    user = await _get_or_create_user(data, session)
    existing_tutor = await session.execute(
        select(Tutors).where(Tutors.user_id == user.id)
    )
    if existing_tutor.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Профиль репетитора для этого пользователя уже существует",
        )

    city = await session.execute(select(Cities).where(Cities.id == DEFAULT_CITY_ID))
    if not city.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Город по умолчанию не найден",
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

    all_grade_names: set[str] = set()
    for subject_data in data.subjects.values():
        all_grade_names.update(subject_data.grades)

    grades_map: dict[str, Grades] = {}
    if all_grade_names:
        grades_result = await session.execute(
            select(Grades).where(Grades.name.in_(all_grade_names))  # type: ignore
        )
        grades_map = {g.name: g for g in grades_result.scalars().all()}

    created_grade_ids: set[int] = set()
    for grade_name in all_grade_names:
        grade = grades_map.get(grade_name)
        if not grade or grade.id in created_grade_ids:
            continue
        session.add(TutorGrades(tutor_id=tutor.id, grade_id=grade.id))
        created_grade_ids.add(grade.id)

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


@router.get("/", response_model=list[TutorFullRead], summary="Поиск репетитора")
async def search_tutors(
    city_id: int | None = Query(None, description="ID города"),
    category_id: int | None = Query(None, description="ID предмета"),
    grade_id: int | None = Query(None, description="ID класса"),
    query: str | None = Query(None, description="Поиск по ФИО"),
    session: AsyncSession = Depends(get_async_session),
):
    stmt = select(Tutors).options(
        joinedload(Tutors.user),
        joinedload(Tutors.tutor_subjects).joinedload(TutorSubjects.category),
        joinedload(Tutors.tutor_subjects).joinedload(TutorSubjects.services),
        joinedload(Tutors.tutor_subjects)
        .joinedload(TutorSubjects.schedules)
        .joinedload(Schedules.booking),
        joinedload(Tutors.grades).joinedload(TutorGrades.grade),
    )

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
        stmt = stmt.join(Tutors.user).where(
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

    result = await session.execute(stmt)
    tutors = result.unique().scalars().all()

    return [
        TutorFullRead(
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
                    schedules=[
                        ScheduleRead.model_validate(s) for s in subject.schedules
                    ],
                )
                for subject in tutor.tutor_subjects
            ],
        )
        for tutor in tutors
    ]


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
