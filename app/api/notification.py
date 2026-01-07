from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from app.db.session import get_db
from app.db.models import Notification, Applicant, Application, User
from app.schemas.Notification import NotificationCreate, NotificationResponse, NotificationWithDetailsResponse
from app.core.dependencies import require_role

router = APIRouter(prefix="/notifications")


@router.post("/", response_model=NotificationResponse, status_code=status.HTTP_201_CREATED)
async def create_notification(
        data: NotificationCreate,
        _: User = Depends(require_role("admin", "moderator")),
        session: AsyncSession = Depends(get_db)
):
    applicant_result = await session.execute(
        select(Applicant).where(Applicant.id == data.applicant_id)
    )
    applicant = applicant_result.scalar_one_or_none()

    if not applicant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Applicant with id {data.applicant_id} not found"
        )

    if data.application_id:
        application_result = await session.execute(
            select(Application).where(Application.id == data.application_id)
        )
        application = application_result.scalar_one_or_none()

        if not application:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Application with id {data.application_id} not found"
            )

        if application.applicant_id != data.applicant_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Application {data.application_id} does not belong to applicant {data.applicant_id}"
            )

    try:
        notification = Notification(
            applicant_id=data.applicant_id,
            application_id=data.application_id,
            type=data.type,
            title=data.title,
            message=data.message
        )

        session.add(notification)
        await session.commit()
        await session.refresh(notification)

        return notification

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create notification: {str(e)}"
        )


@router.get("/applicant/{applicant_id}", response_model=List[NotificationWithDetailsResponse])
async def get_notifications_by_applicant(
        applicant_id: int,
        skip: int = 0,
        limit: int = 100,
        notification_type: Optional[str] = Query(
            None,
            pattern="^(status_change|document_verification|enrollment|general)$"
        ),
        _: User = Depends(require_role("applicant")),
        session: AsyncSession = Depends(get_db)
):
    applicant_result = await session.execute(
        select(Applicant).where(Applicant.id == applicant_id)
    )
    applicant = applicant_result.scalar_one_or_none()

    if not applicant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Applicant with id {applicant_id} not found"
        )

    query = select(
        Notification,
        Applicant.last_name,
        Applicant.first_name,
        Applicant.patronymic,
        Application.application_number
    ).join(
        Applicant, Notification.applicant_id == Applicant.id
    ).outerjoin(  # LEFT JOIN, так как application_id может быть NULL
        Application, Notification.application_id == Application.id
    ).where(
        Notification.applicant_id == applicant_id
    )

    if notification_type:
        query = query.where(Notification.type == notification_type)

    # Сортировка по дате отправки (сначала новые)
    query = query.order_by(Notification.sent_at.desc())

    # Пагинация
    query = query.offset(skip)

    # кол-во записей на страницу
    query = query.limit(limit)

    result = await session.execute(query)
    rows = result.all()

    notifications = []
    for row in rows:
        notification, last_name, first_name, patronymic, app_number = row

        # Формируем ФИО абитуриента
        applicant_name = f"{last_name} {first_name}"
        if patronymic:
            applicant_name += f" {patronymic}"

        notifications.append({
            "id": notification.id,
            "applicant_id": notification.applicant_id,
            "applicant_name": applicant_name,
            "application_id": notification.application_id,
            "application_number": app_number,
            "type": notification.type,
            "title": notification.title,
            "message": notification.message,
            "sent_at": notification.sent_at
        })

    return notifications
