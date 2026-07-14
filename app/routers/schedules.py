from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Schedules, Tutors, Users, ScheduleStatusEnum
from app.database import get_async_session
from app.services.auth import current_active_user
from datetime import date

router = APIRouter()


@router.get("/me", response_model=list[Schedules])
async def get_my_schedules(
    start_date: date = Query(...),
    end_date: date = Query(...),
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    result = await session.execute(select(Tutors).where(Tutors.user_id == user.id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Профиль репетитора не найден")

    stmt = (
        select(Schedules)
        .where(
            Schedules.tutor_id == tutor.id,
            Schedules.schedule_date.between(start_date, end_date),  # type: ignore
        )
        .order_by(Schedules.schedule_date, Schedules.start_time)  # type: ignore
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


@router.post("/", response_model=Schedules, status_code=status.HTTP_201_CREATED)
async def create_schedule_slot(
    slot: Schedules,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    result = await session.execute(select(Tutors).where(Tutors.user_id == user.id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND)

    overlap = await session.execute(
        select(Schedules).where(
            Schedules.tutor_id == tutor.id,
            Schedules.schedule_date == slot.schedule_date,
            Schedules.start_time < slot.end_time,
            Schedules.end_time > slot.start_time,
            Schedules.status != ScheduleStatusEnum.booked,
        )
    )
    if overlap.scalars().first():
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Слот пересекается с существующим"
        )

    slot.tutor_id = tutor.id
    session.add(slot)
    await session.commit()
    await session.refresh(slot)
    return slot


@router.patch("/{slot_id}", response_model=Schedules)
async def update_schedule_slot(
    slot_id: int,
    data: dict,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    result = await session.execute(select(Schedules).where(Schedules.id == slot_id))
    db_slot = result.scalar_one_or_none()
    if not db_slot:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Слот не найден")
    if db_slot.status == ScheduleStatusEnum.booked:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Нельзя изменять забронированный слот"
        )
    for k, v in data.items():
        setattr(db_slot, k, v)
    session.add(db_slot)
    await session.commit()
    await session.refresh(db_slot)
    return db_slot


@router.delete("/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule_slot(
    slot_id: int,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    result = await session.execute(select(Schedules).where(Schedules.id == slot_id))
    db_slot = result.scalar_one_or_none()
    if not db_slot:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    if db_slot.status == ScheduleStatusEnum.booked:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Нельзя удалять забронированный слот"
        )
    await session.delete(db_slot)
    await session.commit()
