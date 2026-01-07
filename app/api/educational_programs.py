from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models import EducationalProgram, User
from app.schemas.EP import EducationalProgramCreate, EducationalProgramResponse
from app.core.dependencies import get_current_user, require_role

router = APIRouter(prefix="/educational-programs")


@router.post("/", response_model=EducationalProgramResponse, status_code=status.HTTP_201_CREATED)
async def create_educational_program(
        data: EducationalProgramCreate,
        _: User = Depends(require_role("admin")),
        session: AsyncSession = Depends(get_db)
):
    existing = await session.execute(
        select(EducationalProgram).where(EducationalProgram.code == data.code)
    )

    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Educational program with code '{data.code}' already exists"
        )

    try:
        program = EducationalProgram(
            code=data.code,
            name=data.name,
            faculty=data.faculty,
            study_form=data.study_form,
            available_places=data.available_places
        )

        session.add(program)
        await session.commit()
        await session.refresh(program)

        return program

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create educational program: {str(e)}"
        )


@router.get("/code/{code}", response_model=EducationalProgramResponse)
async def get_educational_program_by_code(
        code: str,
        _: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(EducationalProgram).where(EducationalProgram.code == code)
    )
    program = result.scalar_one_or_none()

    if not program:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Educational program with code '{code}' not found"
        )

    return program
