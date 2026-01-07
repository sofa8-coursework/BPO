from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field


class StudentRecordBase(BaseModel):
    student_id_number: str = Field(..., min_length=1, max_length=50)
    enrollment_order_number: Optional[str] = Field(None, max_length=100)
    enrollment_date: Optional[date] = None
    group_number: Optional[str] = Field(None, max_length=20)


class StudentRecordCreate(StudentRecordBase):
    application_id: int = Field(..., gt=0)


class StudentRecordUpdate(BaseModel):
    enrollment_order_number: Optional[str] = Field(None, max_length=100)
    enrollment_date: Optional[date] = None
    group_number: Optional[str] = Field(None, max_length=20)


class StudentRecordResponse(StudentRecordBase):
    id: int
    application_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class StudentRecordWithDetailsResponse(BaseModel):
    id: int
    application_id: int
    application_number: str
    student_id_number: str
    student_name: str  # ФИО студента
    program_name: str  # Название программы
    faculty: str      # Факультет
    enrollment_order_number: Optional[str]
    enrollment_date: Optional[date]
    group_number: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True