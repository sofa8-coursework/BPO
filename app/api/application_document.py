from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
import shutil
from pathlib import Path
import uuid

from app.db.session import get_db
from app.db.models import ApplicationDocument, Application, Applicant
from app.db.models import User
from app.schemas.Application_document import ApplicationDocumentResponse, ApplicationDocumentWithDetailsResponse
from app.core.dependencies import require_role
from app.core.security import get_current_user

router = APIRouter(prefix="/application-documents")

# Путь хранения документов
UPLOAD_DIR = Path("uploads/application_documents")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Разрешенные типы файлов для загружаемых файлов
ALLOWED_EXTENSIONS = {
    'passport': ['.jpg', '.jpeg', '.png', '.pdf'],
    'diploma': ['.jpg', '.jpeg', '.png', '.pdf'],
    'photo': ['.jpg', '.jpeg', '.png'],
    'medical_certificate': ['.jpg', '.jpeg', '.png', '.pdf'],
    'other': ['.jpg', '.jpeg', '.png', '.pdf', '.doc', '.docx']
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

@router.post("/upload", response_model=ApplicationDocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_application_document(
        application_id: int = Query(..., gt=0),
        document_type: str = Query(..., pattern="^(passport|diploma|photo|medical_certificate|other)$"),
        file: UploadFile = File(...),
        _: User = Depends(require_role("applicant")),
        session: AsyncSession = Depends(get_db)
):
    application_result = await session.execute(
        select(Application).where(Application.id == application_id)
    )
    application = application_result.scalar_one_or_none()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with id {application_id} not found"
        )

    # Перемещает указатель чтения/записи в КОНЕЦ файла
    # 0 - смещение (offset)
    # 2 - откуда считать (SEEK_END = конец файла)
    file.file.seek(0, 2)

    # tell() возвращает размер файла в байтах
    file_size = file.file.tell()

    # Возвращает указатель в начало файла
    file.file.seek(0)

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size too large. Maximum size is {MAX_FILE_SIZE // (1024 * 1024)} MB"
        )

    # Проверка расширения файла
    file_extension = Path(file.filename).suffix.lower()
    allowed_extensions = ALLOWED_EXTENSIONS.get(document_type, [])

    if file_extension not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File extension {file_extension} not allowed for document type '{document_type}'. "
                   f"Allowed extensions: {', '.join(allowed_extensions)}"
        )

    # Генерация имени файла
    unique_filename = f"{uuid.uuid4()}{file_extension}"

    application_dir = UPLOAD_DIR / str(application_id)
    application_dir.mkdir(exist_ok=True)

    file_path = application_dir / unique_filename

    try:
        # Сохранение файла
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        document = ApplicationDocument(
            application_id=application_id,
            document_type=document_type,
            file_name=file.filename,  # Оригинальное имя
            file_path=str(file_path),  # Путь к сохраненному файлу
            verification_status="pending"
        )

        session.add(document)
        await session.commit()
        await session.refresh(document)

        return document

    except Exception as e:
        # Удаление файла, если что-то пошло не так
        if file_path.exists():
            file_path.unlink()

        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload document: {str(e)}"
        )


@router.get("/", response_model=List[ApplicationDocumentWithDetailsResponse])
async def get_application_documents(
        skip: int = 0,
        limit: int = 100,
        application_id: Optional[int] = Query(None, gt=0),
        document_type: Optional[str] = Query(None, pattern="^(passport|diploma|photo|medical_certificate|other)$"),
        verification_status: Optional[str] = Query(None, pattern="^(pending|verified|rejected)$"),
        current_user: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_db)
):
    # Получаем applicant_id для текущего пользователя (если он applicant)
    applicant_id = None
    if current_user.role == 'applicant':
        # Находим applicant_id для текущего пользователя
        applicant_stmt = select(Applicant.id).where(Applicant.user_id == current_user.id)
        applicant_result = await session.execute(applicant_stmt)
        applicant = applicant_result.scalar_one_or_none()

        if not applicant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Профиль абитуриента не найден"
            )
        applicant_id = applicant

    # Строим запрос с учетом роли
    query = (select(
        ApplicationDocument,
        Application.application_number,
        Applicant.last_name,
        Applicant.first_name,
        Applicant.patronymic
    )
             .join(Application, ApplicationDocument.application_id == Application.id)
             .join(Applicant, Application.applicant_id == Applicant.id)
             )

    # Фильтр для абитуриентов
    if current_user.role == 'applicant':
        query = query.where(Applicant.id == applicant_id)
    elif current_user.role not in ['admin', 'moderator']:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для доступа"
        )

    # Дополнительные фильтры с проверкой прав
    if application_id:
        if current_user.role == 'applicant':
            # Проверяем принадлежность заявления
            app_check = select(Application.id).where(
                (Application.id == application_id) &
                (Application.applicant_id == applicant_id)
            ).exists()
            check_result = await session.execute(select(app_check))
            if not check_result.scalar():
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Доступ к этому заявлению запрещен"
                )

        query = query.where(ApplicationDocument.application_id == application_id)

    if document_type:
        query = query.where(ApplicationDocument.document_type == document_type)

    if verification_status:
        query = query.where(ApplicationDocument.verification_status == verification_status)

    # Пагинация
    query = query.order_by(ApplicationDocument.uploaded_at.desc())
    query = query.offset(skip)
    query = query.limit(limit)

    # Выполняем запрос
    result = await session.execute(query)
    rows = result.all()

    # Формируем ответ
    documents = []
    for doc, app_number, last_name, first_name, patronymic in rows:
        applicant_name = f"{last_name} {first_name}"
        if patronymic:
            applicant_name += f" {patronymic}"

        documents.append({
            "id": doc.id,
            "application_id": doc.application_id,
            "application_number": app_number,
            "applicant_name": applicant_name,
            "document_type": doc.document_type,
            "file_name": doc.file_name,
            "file_path": doc.file_path,
            "verification_status": doc.verification_status,
            "uploaded_at": doc.uploaded_at
        })

    return documents


@router.put("/{document_id}/verify", response_model=ApplicationDocumentResponse)
async def verify_document(
        document_id: int,
        verification_status: str = Query(..., pattern="^(verified|rejected)$"),
        _: User = Depends(require_role("admin", "moderator")),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(ApplicationDocument).where(ApplicationDocument.id == document_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document with id {document_id} not found"
        )

    try:
        document.verification_status = verification_status
        await session.commit()
        await session.refresh(document)

        return document

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to verify document: {str(e)}"
        )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_application_document(
        document_id: int,
        _: User = Depends(require_role("admin", "moderator")),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(ApplicationDocument).where(ApplicationDocument.id == document_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document with id {document_id} not found"
        )

    # Удаление записи из базы данных
    try:
        file_path = Path(document.file_path)
        if file_path.exists():
            file_path.unlink()

        await session.delete(document)
        await session.commit()

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document: {str(e)}"
        )
