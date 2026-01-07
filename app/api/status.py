from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models import Status, User
from app.schemas.Status import StatusCreate, StatusResponse
from app.core.dependencies import require_role

router = APIRouter(prefix="/statuses")


@router.post("/", response_model=StatusResponse, status_code=status.HTTP_201_CREATED)
async def create_status(
        data: StatusCreate,
        _: User = Depends(require_role("admin")),
        session: AsyncSession = Depends(get_db)
):
    existing = await session.execute(
        select(Status).where(Status.name == data.name)
    )

    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Статус с названием '{data.name}' уже существует"
        )

    try:
        status_obj = Status(
            name=data.name,
            description=data.description
        )

        session.add(status_obj)
        await session.commit()
        await session.refresh(status_obj)

        return status_obj

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при создании статуса: {str(e)}"
        )


@router.get("/name/{status_name}", response_model=StatusResponse)
async def get_status_by_name(
        status_name: str,
        _: User = Depends(require_role("admin", "moderator")),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Status).where(Status.name == status_name)
    )
    status_obj = result.scalar_one_or_none()

    if not status_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Status with name '{status_name}' not found"
        )

    return status_obj


@router.delete("/{status_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_status(
        status_id: int,
        _: User = Depends(require_role("admin")),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Status).where(Status.id == status_id)
    )
    status_obj = result.scalar_one_or_none()

    if not status_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Статус с id {status_id} не найден"
        )

    # Проверяем, нет ли связанных заявлений с этим статусом перед удалением
    from app.db.models import Application
    related_applications = await session.execute(
        select(Application).where(Application.status_id == status_id)
    )

    if related_applications.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Невозможно удалить запись о статусе. "
                   "Данный статус присвоен заявлению."
        )

    try:
        await session.delete(status_obj)
        await session.commit()

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка удаления статуса: {str(e)}"
        )
