from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models import StudentRecord, Application, Applicant, EducationalProgram, User
from app.schemas.Students_records import (
    StudentRecordCreate,
    StudentRecordUpdate,
    StudentRecordResponse,
    StudentRecordWithDetailsResponse
)
from app.core.dependencies import get_current_user, require_role

router = APIRouter(prefix="/student-records")


@router.post("/", response_model=StudentRecordResponse, status_code=status.HTTP_201_CREATED)
async def create_student_record(
        data: StudentRecordCreate,
        _: User = Depends(require_role("admin", "moderator")),
        session: AsyncSession = Depends(get_db)
):
    application_result = await session.execute(
        select(Application).where(Application.id == data.application_id)
    )
    application = application_result.scalar_one_or_none()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with id {data.application_id} not found"
        )

    # Проверка, не создано ли уже личное дело для этого заявления
    existing_record = await session.execute(
        select(StudentRecord).where(StudentRecord.application_id == data.application_id)
    )

    if existing_record.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Student record already exists for application {data.application_id}"
        )

    # Проверка уникальности номера студенческого билета
    existing_id_number = await session.execute(
        select(StudentRecord).where(StudentRecord.student_id_number == data.student_id_number)
    )

    if existing_id_number.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Student ID number '{data.student_id_number}' already exists"
        )

    try:
        student_record = StudentRecord(
            application_id=data.application_id,
            student_id_number=data.student_id_number,
            enrollment_order_number=data.enrollment_order_number,
            enrollment_date=data.enrollment_date,
            group_number=data.group_number
        )

        session.add(student_record)
        await session.commit()
        await session.refresh(student_record)

        return student_record

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create student record: {str(e)}"
        )


from typing import Optional
from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_


@router.get("/student-id/{student_id_number}", response_model=StudentRecordWithDetailsResponse)
async def get_student_record_by_id_number(
        student_id_number: str,
        current_user: User = Depends(get_current_user),  # Добавляем зависимость для текущего пользователя
        session: AsyncSession = Depends(get_db)
):
    # Строим базовый запрос
    query = (
        select(
            StudentRecord,
            Application.application_number,
            Applicant.last_name,
            Applicant.first_name,
            Applicant.patronymic,
            EducationalProgram.name,
            EducationalProgram.faculty,
            Applicant.id.label('applicant_id')  # Добавляем applicant_id для проверки
        )
        .join(Application, StudentRecord.application_id == Application.id)
        .join(Applicant, Application.applicant_id == Applicant.id)
        .join(EducationalProgram, Application.program_id == EducationalProgram.id)
        .where(StudentRecord.student_id_number == student_id_number)
    )

    result = await session.execute(query)
    row = result.first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student record with ID number '{student_id_number}' not found"
        )

    record, app_number, last_name, first_name, patronymic, prog_name, faculty_name, applicant_id = row

    # Проверяем права доступа
    if current_user.role == 'applicant':
        # Для абитуриента проверяем, что запись принадлежит ему

        # Находим applicant_id текущего пользователя
        user_applicant_query = select(Applicant.id).where(Applicant.user_id == current_user.id)
        user_applicant_result = await session.execute(user_applicant_query)
        user_applicant_id = user_applicant_result.scalar_one_or_none()

        if not user_applicant_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Профиль абитуриента не найден"
            )

        # Проверяем, что найденная запись принадлежит текущему абитуриенту
        if applicant_id != user_applicant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Доступ к этой записи запрещен"
            )

    elif current_user.role not in ['admin', 'moderator']:
        # Для других ролей (если есть) - отклоняем доступ
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для доступа к записи"
        )

    # Формируем имя студента
    student_name = f"{last_name} {first_name}"
    if patronymic:
        student_name += f" {patronymic}"

    return {
        "id": record.id,
        "application_id": record.application_id,
        "application_number": app_number,
        "student_id_number": record.student_id_number,
        "student_name": student_name,
        "program_name": prog_name,
        "faculty": faculty_name,
        "enrollment_order_number": record.enrollment_order_number,
        "enrollment_date": record.enrollment_date,
        "group_number": record.group_number,
        "created_at": record.created_at
    }


@router.put("/{record_id}", response_model=StudentRecordResponse)
async def update_student_record(
        record_id: int,
        data: StudentRecordUpdate,
        _: User = Depends(require_role("admin")),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(StudentRecord).where(StudentRecord.id == record_id)
    )
    student_record = result.scalar_one_or_none()

    if not student_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student record with id {record_id} not found"
        )

    try:
        update_data = data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(student_record, field, value)

        await session.commit()
        await session.refresh(student_record)

        return student_record

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update student record: {str(e)}"
        )


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student_record(
        record_id: int,
        _: User = Depends(require_role("admin")),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(StudentRecord).where(StudentRecord.id == record_id)
    )
    student_record = result.scalar_one_or_none()

    if not student_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student record with id {record_id} not found"
        )

    try:
        await session.delete(student_record)
        await session.commit()

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete student record: {str(e)}"
        )
