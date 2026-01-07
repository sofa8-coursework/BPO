from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List
from datetime import datetime

from app.db.session import get_db
from app.db.models import Application, Applicant, EducationalProgram, Status, User
from app.core.security import get_current_user
from app.core.dependencies import require_role
from app.schemas.Application import (
    ApplicationCreate, ApplicationUpdate,
    ApplicationResponse, ApplicationWithDetailsResponse
)

router = APIRouter(prefix="/applications")


@router.post("/", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
async def create_application(
        data: ApplicationCreate,
        _: User = Depends(require_role("applicant")),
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

    program_result = await session.execute(
        select(EducationalProgram).where(EducationalProgram.id == data.program_id)
    )
    program = program_result.scalar_one_or_none()

    if not program:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Educational program with id {data.program_id} not found"
        )

    status_result = await session.execute(
        select(Status).where(Status.id == data.status_id)
    )
    status_obj = status_result.scalar_one_or_none()

    if not status_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Status with id {data.status_id} not found"
        )

    # Проверяем, не подал ли уже абитуриент заявление на эту программу
    existing_application = await session.execute(
        select(Application).where(
            and_(
                Application.applicant_id == data.applicant_id,
                Application.program_id == data.program_id
            )
        )
    )

    if existing_application.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Applicant already has an application for this program"
        )

    try:
        # Формат номера заявления: APP-ГГГГ-ПОСЛЕДОВАТЕЛЬНЫЙ_НОМЕР
        current_year = datetime.now().year

        # Номер последней записи, чтобы выдать следующей
        last_app_query = select(func.max(Application.application_number)) \
            .where(Application.application_number.like(f"APP-{current_year}-%"))

        last_app_result = await session.execute(last_app_query)
        last_app_number = last_app_result.scalar_one_or_none()

        if last_app_number:
            last_num = int(last_app_number.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1

        application_number = f"APP-{current_year}-{new_num:06d}"

        # Создаем заявление со сгенерированным номером
        application = Application(
            application_number=application_number,
            applicant_id=data.applicant_id,
            program_id=data.program_id,
            status_id=data.status_id,
            priority=data.priority,
            exam_score=data.exam_score,
        )

        session.add(application)
        await session.commit()
        await session.refresh(application)

        return application

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create application: {str(e)}"
        )


@router.get("/number/{application_number}", response_model=ApplicationWithDetailsResponse)
async def get_application_by_number(
        application_number: str,
        current_user: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(
            Application,
            Applicant.last_name,
            Applicant.first_name,
            Applicant.patronymic,
            EducationalProgram.name,
            EducationalProgram.faculty,
            Status.name.label("status_name")
        )
        .join(Applicant, Application.applicant_id == Applicant.id)
        .join(EducationalProgram, Application.program_id == EducationalProgram.id)
        .join(Status, Application.status_id == Status.id)
        .where(Application.application_number == application_number)
    )
    application = result.scalar_one_or_none()

    if current_user.role == 'applicant':
        applicant_result = await session.execute(
            select(Applicant).where(Applicant.user_id == current_user.id)
        )
        current_applicant = applicant_result.scalar_one_or_none()

        if not current_applicant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Applicant profile not found for current user"
            )

        if application.applicant_id != current_applicant.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only update your own applications"
            )

    row = result.first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with number '{application_number}' not found"
        )

    app, last_name, first_name, patronymic, prog_name, faculty, status_name = row

    applicant_name = f"{last_name} {first_name}"
    if patronymic:
        applicant_name += f" {patronymic}"

    return {
        "id": app.id,
        "application_number": app.application_number,
        "applicant_id": app.applicant_id,
        "applicant_name": applicant_name,
        "program_id": app.program_id,
        "program_name": prog_name,
        "faculty": faculty,
        "status_id": app.status_id,
        "status_name": status_name,
        "submission_date": app.submission_date,
        "priority": app.priority,
        "exam_score": app.exam_score,
        "created_at": app.created_at
    }


@router.put("/{application_id}", response_model=ApplicationResponse)
async def update_application(
        application_id: int,
        data: ApplicationUpdate,
        current_user: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Application).where(Application.id == application_id)
    )
    application = result.scalar_one_or_none()

    if current_user.role == 'applicant':
        applicant_result = await session.execute(
            select(Applicant).where(Applicant.user_id == current_user.id)
        )
        current_applicant = applicant_result.scalar_one_or_none()

        if not current_applicant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Applicant profile not found for current user"
            )

        if application.applicant_id != current_applicant.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only update your own applications"
            )

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with id {application_id} not found"
        )

    if data.status_id:
        status_result = await session.execute(
            select(Status).where(Status.id == data.status_id)
        )
        if not status_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Status with id {data.status_id} not found"
            )

    try:
        # Обновляем поля
        update_data = data.dict(exclude_unset=True)

        # Если устанавливаем статус "подано" и submission_date еще не установлен, устанавливаем текущую дату
        if data.status_id and data.status_id == 2 and not application.submission_date:  # 2 = submitted
            update_data["submission_date"] = datetime.now()

        for field, value in update_data.items():
            setattr(application, field, value)

        await session.commit()
        await session.refresh(application)

        return application

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update application: {str(e)}"
        )


@router.post("/{application_id}/submit", response_model=ApplicationResponse)
async def submit_application(
        application_id: int,
        _: User = Depends(require_role("applicant")),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Application).where(Application.id == application_id)
    )
    application = result.scalar_one_or_none()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with id {application_id} not found"
        )

    if application.submission_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Application already submitted"
        )

    try:
        # Получаем статус "подано" (id=2)
        status_result = await session.execute(
            select(Status).where(Status.name == "submitted")
        )
        submitted_status = status_result.scalar_one_or_none()

        if not submitted_status:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Submitted status not found in database"
            )

        application.status_id = submitted_status.id
        application.submission_date = datetime.now()

        await session.commit()
        await session.refresh(application)

        return application

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit application: {str(e)}"
        )


@router.get("/applicant/{applicant_id}", response_model=List[ApplicationResponse])
async def get_applications_by_applicant(
        applicant_id: int,
        _: User = Depends(require_role("admin", "moderator")),
        current_user: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_db)
):

    if current_user.role == 'applicant':
        applicant_result = await session.execute(
            select(Applicant).where(Applicant.user_id == current_user.id)
        )
        current_applicant = applicant_result.scalar_one_or_none()

        if not current_applicant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Applicant profile not found for current user"
            )

        if application.applicant_id != current_applicant.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only update your own applications"
            )

    applicant_result = await session.execute(
        select(Applicant).where(Applicant.id == applicant_id)
    )
    if not applicant_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Applicant with id {applicant_id} not found"
        )

    result = await session.execute(
        select(Application)
        .where(Application.applicant_id == applicant_id)
        .order_by(Application.created_at.desc())
    )

    applications = result.scalars().all()
    return applications
