from fastapi import APIRouter, Depends, Query
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import FakeActivity
from app.database import get_async_session

router = APIRouter(prefix="/fake-activity", tags=["Активность"])


@router.get("/", response_model=list[FakeActivity])
async def get_fake_activity(
    city_id: int = Query(...),
    limit: int = Query(10, ge=1, le=50),
    session: AsyncSession = Depends(get_async_session),
):
    stmt = (
        select(FakeActivity)
        .where(FakeActivity.city_id == city_id)
        .order_by(FakeActivity.created_at.desc())  # type: ignore
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())
