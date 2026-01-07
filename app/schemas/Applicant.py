from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field


class ApplicantBase(BaseModel):
    last_name: str = Field(..., min_length=1, max_length=100)
    first_name: str = Field(..., min_length=1, max_length=100)
    patronymic: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    birth_date: Optional[date] = None


class ApplicantCreate(ApplicantBase):
    user_id: int = Field(..., gt=0)  # user_id должен быть положительным


class ApplicantUpdate(BaseModel):
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    patronymic: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    birth_date: Optional[date] = None


class ApplicantResponse(ApplicantBase):
    id: int
    user_id: int

    class Config:
        from_attributes = True