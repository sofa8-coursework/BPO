from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ApplicationBase(BaseModel):
    applicant_id: int = Field(..., gt=0)
    program_id: int = Field(..., gt=0)
    status_id: int = Field(default=1, gt=0)  # По умолчанию статус "черновик"
    priority: int = Field(default=1, ge=1, le=5)
    exam_score: Optional[float] = Field(None, ge=0, le=100)


class ApplicationCreate(ApplicationBase):
    pass


class ApplicationUpdate(BaseModel):
    status_id: Optional[int] = Field(None, gt=0)
    priority: Optional[int] = Field(None, ge=1, le=5)
    exam_score: Optional[float] = Field(None, ge=0, le=100)
    submission_date: Optional[datetime] = None


class ApplicationResponse(BaseModel):
    id: int
    application_number: str
    applicant_id: int
    program_id: int
    status_id: int
    submission_date: Optional[datetime]
    priority: int
    exam_score: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True


class ApplicationWithDetailsResponse(BaseModel):
    id: int
    application_number: str
    applicant_id: int
    applicant_name: str  # ФИО абитуриента
    program_id: int
    program_name: str    # Название программы
    faculty: str         # Факультет
    status_id: int
    status_name: str     # Название статуса
    submission_date: Optional[datetime]
    priority: int
    exam_score: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True