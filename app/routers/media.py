from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Media, Tutors, Users
from app.database import get_async_session
from app.services.auth import current_active_user

router = APIRouter(prefix="/media", tags=["media"])


@router.get("/tutor/{tutor_id}", response_model=list[Media])
async def get_tutor_media(
    tutor_id: int, session: AsyncSession = Depends(get_async_session)
):
    stmt = (
        select(Media)
        .where(Media.tutor_id == tutor_id)
        .order_by(Media.published_at.desc())  # type: ignore
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


@router.post("/", response_model=Media, status_code=status.HTTP_201_CREATED)
async def create_media(
    media: Media,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    result = await session.execute(select(Tutors).where(Tutors.user_id == user.id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    media.tutor_id = tutor.id
    session.add(media)
    await session.commit()
    await session.refresh(media)
    return media


@router.patch("/{media_id}", response_model=Media)
async def update_media(
    media_id: int,
    data: dict,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    result = await session.execute(select(Media).where(Media.id == media_id))
    db_media = result.scalar_one_or_none()
    if not db_media:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    for k, v in data.items():
        setattr(db_media, k, v)
    session.add(db_media)
    await session.commit()
    await session.refresh(db_media)
    return db_media


@router.delete("/{media_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_media(
    media_id: int,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    result = await session.execute(select(Media).where(Media.id == media_id))
    db_media = result.scalar_one_or_none()
    if not db_media:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    await session.delete(db_media)
    await session.commit()
