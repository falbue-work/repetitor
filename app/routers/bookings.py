from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
import random
from app.models import Bookings, Schedules, Users, ScheduleStatusEnum
from app.database import get_async_session
from app.services.auth import current_active_user

router = APIRouter()


@router.post("/", response_model=Bookings, status_code=status.HTTP_201_CREATED)
async def create_booking(
    booking: Bookings,
    user: Users | None = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(
        select(Schedules).where(Schedules.id == booking.schedule_id)
    )
    slot = result.scalar_one_or_none()
    if not slot or slot.status != ScheduleStatusEnum.free:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Слот недоступен для бронирования"
        )

    existing = await session.execute(
        select(Bookings).where(Bookings.schedule_id == booking.schedule_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status.HTTP_409_CONFLICT, "Слот уже забронирован")

    if user:
        booking.student_id = user.id
    else:
        if not booking.guest_name:
            booking.guest_name = f"Гость{random.randint(10000, 99999)}"

    slot.status = ScheduleStatusEnum.booked
    session.add(slot)
    session.add(booking)
    await session.commit()
    await session.refresh(booking)
    return booking


@router.get("/me", response_model=list[Bookings])
async def get_my_bookings(
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    stmt = (
        select(Bookings)
        .where(Bookings.student_id == user.id)
        .order_by(Bookings.created_at.desc())  # type: ignore
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


@router.get("/tutor/{tutor_id}", response_model=list[Bookings])
async def get_tutor_bookings(
    tutor_id: int,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    stmt = (
        select(Bookings)
        .join(Schedules)
        .where(Schedules.tutor_id == tutor_id)
        .order_by(Bookings.created_at.desc())  # type: ignore
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())
