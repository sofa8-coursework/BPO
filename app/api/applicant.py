from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models import Applicant, User
from app.core.security import get_current_user
from app.core.dependencies import require_role
from app.schemas.Applicant import(
    ApplicantCreate,
    ApplicantUpdate,
    ApplicantResponse
)

router = APIRouter(prefix="/applicants")


@router.post("/", response_model=ApplicantResponse, status_code=status.HTTP_201_CREATED)
async def create_applicant(
    data: ApplicantCreate,
    _: User = Depends(require_role("applicant")),
    session: AsyncSession = Depends(get_db)
):

    user_result = await session.execute(
        select(User).where(User.id == data.user_id)
    )
    user = user_result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {data.user_id} not found"
        )

    existing_applicant = await session.execute(
        select(Applicant).where(Applicant.user_id == data.user_id)
    )

    if existing_applicant.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Applicant already exists for user_id {data.user_id}"
        )

    try:
        applicant = Applicant(
            user_id=data.user_id,
            last_name=data.last_name,
            first_name=data.first_name,
            patronymic=data.patronymic,
            phone=data.phone,
            address=data.address,
            birth_date=data.birth_date
        )

        session.add(applicant)
        await session.commit()
        await session.refresh(applicant)

        return applicant

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create applicant: {str(e)}"
        )


@router.get("/{applicant_id}", response_model=ApplicantResponse)
async def get_applicant(
        applicant_id: int,
        _: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Applicant).where(Applicant.id == applicant_id)
    )
    applicant = result.scalar_one_or_none()

    if not applicant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Applicant with id {applicant_id} not found"
        )

    return applicant


@router.put("/{applicant_id}", response_model=ApplicantResponse)
async def update_applicant(
        applicant_id: int,
        data: ApplicantUpdate,
        _: User = Depends(require_role("admin", "moderator")),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Applicant).where(Applicant.id == applicant_id)
    )
    applicant = result.scalar_one_or_none()

    if not applicant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Applicant with id {applicant_id} not found"
        )

    try:
        update_data = data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(applicant, field, value)

        await session.commit()
        await session.refresh(applicant)

        return applicant

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update applicant: {str(e)}"
        )


@router.delete("/{applicant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_applicant(
        applicant_id: int,
        _: User = Depends(require_role("admin")),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Applicant).where(Applicant.id == applicant_id)
    )
    applicant = result.scalar_one_or_none()

    if not applicant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Applicant with id {applicant_id} not found"
        )

    try:
        await session.delete(applicant)
        await session.commit()

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete applicant: {str(e)}"
        )
