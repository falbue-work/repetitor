from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone
import re
from app.models import QAItems, Users
from app.database import get_async_session
from app.services.auth import current_active_user

router = APIRouter()

CYRILLIC_PATTERN = re.compile(r"^[а-яА-ЯёЁ\s\W]+$")


@router.get("/tutor/{tutor_id}", response_model=list[QAItems])
async def get_tutor_qa(
    tutor_id: int, session: AsyncSession = Depends(get_async_session)
):
    stmt = (
        select(QAItems)
        .where(QAItems.tutor_id == tutor_id)
        .order_by(QAItems.question_published_at.desc())  # type: ignore
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


@router.post("/", response_model=QAItems, status_code=status.HTTP_201_CREATED)
async def create_question(
    item: QAItems, session: AsyncSession = Depends(get_async_session)
):
    if not CYRILLIC_PATTERN.match(item.question_text.strip()):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Вопрос может содержать только кириллицу и знаки препинания",
        )
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


@router.patch("/{item_id}/answer", response_model=QAItems)
async def answer_question(
    item_id: int,
    answer_text: str,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    result = await session.execute(select(QAItems).where(QAItems.id == item_id))
    db_item = result.scalar_one_or_none()
    if not db_item:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Вопрос не найден")
    db_item.answer_text = answer_text
    db_item.answer_published_at = datetime.now(timezone.utc).replace(tzinfo=None)
    session.add(db_item)
    await session.commit()
    await session.refresh(db_item)
    return db_item
