import mimetypes
import os
import uuid
from pathlib import Path

from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_async_session
from app.models import Media, MediaLike, MediaTypeEnum, Tutors, Users
from app.schemas.media import MediaCreate, MediaRead
from app.schemas.reactions import LikeResponse
from app.services.auth import current_active_user, current_user_optional
from app.utils.config import config
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
    status,
)

router = APIRouter()

# Получаем путь из конфига
UPLOAD_DIR = config.MEDIA_PATH
Path(UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/webm"}
MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 МБ


async def _require_tutor(user: Users, session: AsyncSession) -> Tutors:
    result = await session.execute(select(Tutors).where(Tutors.user_id == user.id))
    tutor = result.scalar_one_or_none()
    if not tutor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Профиль репетитора не найден")
    return tutor


@router.get("/{media}")
async def get_media(media: str):
    if ".." in media or media.startswith("/"):
        raise HTTPException(status_code=400, detail="Некорректное имя файла")

    file_path = Path(UPLOAD_DIR) / media

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Медиа не найдено")

    media_type, _ = mimetypes.guess_type(str(file_path))
    return FileResponse(
        path=str(file_path),
        media_type=media_type or "application/octet-stream",
        filename=media,
    )


@router.get(
    "/tutor/{tutor_id}", response_model=list[MediaRead], summary="Медиа репетитора"
)
async def get_tutor_media(
    tutor_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    stmt = (
        select(Media)
        .where(Media.tutor_id == tutor_id)
        .order_by(Media.published_at.desc())  # type: ignore
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


@router.post(
    "/",
    response_model=MediaRead,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить медиа по URL",
)
async def create_media_by_url(
    data: MediaCreate,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Доступ только для репетиторов")

    tutor = await _require_tutor(user, session)

    media = Media(
        tutor_id=tutor.id,
        url=data.url,
        title=data.title,
        type=data.type,
        subject_id=data.subject_id,
    )
    session.add(media)
    await session.commit()
    await session.refresh(media)
    return media


@router.post(
    "/upload",
    response_model=MediaRead,
    status_code=status.HTTP_201_CREATED,
    summary="Загрузить файл",
    description="Загружает фото (JPG, PNG, WebP) или видео (MP4, WebM) до 50 МБ.",
)
async def upload_media(
    file: UploadFile = File(...),
    title: str = Form("Материал"),
    media_type: str = Form(..., description="photo или video"),
    subject_id: int | None = Form(None),
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Доступ только для репетиторов")

    tutor = await _require_tutor(user, session)

    # Проверяем тип файла
    if media_type == "photo" and file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Для фото принимаются: JPG, PNG, WebP"
        )
    if media_type == "video" and file.content_type not in ALLOWED_VIDEO_TYPES:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Для видео принимаются: MP4, WebM"
        )

    contents = await file.read()

    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Файл превышает 50 МБ"
        )

    # Сохраняем файл
    original_name = file.filename or "file"
    ext = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else "bin"
    filename = f"{uuid.uuid4()}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    with open(filepath, "wb") as f:
        f.write(contents)

    media_type_enum = (
        MediaTypeEnum.photo if media_type == "photo" else MediaTypeEnum.video
    )

    media = Media(
        tutor_id=tutor.id,
        url=f"/uploads/{filename}",
        title=title or original_name,
        type=media_type_enum,
        subject_id=subject_id,
    )
    session.add(media)
    await session.commit()
    await session.refresh(media)
    return media


@router.patch("/{media_id}", response_model=MediaRead, summary="Обновить медиа")
async def update_media(
    media_id: int,
    data: MediaCreate,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Доступ только для репетиторов")

    result = await session.execute(select(Media).where(Media.id == media_id))
    db_media = result.scalar_one_or_none()
    if not db_media:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Медиа не найдено")

    update_data = data.model_dump(exclude_unset=True)
    for k, v in update_data.items():
        setattr(db_media, k, v)

    session.add(db_media)
    await session.commit()
    await session.refresh(db_media)
    return db_media


@router.delete(
    "/{media_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удалить медиа"
)
async def delete_media(
    media_id: int,
    user: Users = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if user.role != "tutor":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Доступ только для репетиторов")

    result = await session.execute(select(Media).where(Media.id == media_id))
    db_media = result.scalar_one_or_none()
    if not db_media:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Медиа не найдено")

    # Удаляем физический файл если он локальный
    if db_media.url.startswith("/uploads/"):
        filepath = db_media.url.lstrip("/")
        if os.path.exists(filepath):
            os.remove(filepath)

    await session.delete(db_media)
    await session.commit()


@router.post(
    "/{media_id}/like",
    response_model=LikeResponse,
    summary="Лайк / снятие лайка",
)
async def toggle_media_like(
    media_id: int,
    request: Request,
    user: Users | None = Depends(current_user_optional),
    session: AsyncSession = Depends(get_async_session),
):
    media = await session.get(Media, media_id)
    if not media:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Медиа не найдено")

    ip = request.client.host if request.client else "unknown"

    if user:
        stmt = select(MediaLike).where(
            MediaLike.media_id == media_id,
            MediaLike.user_id == user.id,
        )
    else:
        stmt = select(MediaLike).where(
            MediaLike.media_id == media_id,
            MediaLike.user_id.is_(None),  # type: ignore[union-attr]
            MediaLike.ip_address == ip,
        )

    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        await session.delete(existing)
        media.likes_count = max(0, media.likes_count - 1)
        liked = False
    else:
        session.add(
            MediaLike(
                media_id=media_id,
                user_id=user.id if user else None,
                ip_address=None if user else ip,
            )
        )
        media.likes_count += 1
        liked = True

    session.add(media)
    await session.commit()
    await session.refresh(media)

    return LikeResponse(media_id=media_id, liked=liked, likes_count=media.likes_count)
