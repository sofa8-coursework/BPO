from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class NotificationBase(BaseModel):
    type: str = Field(
        ...,
        pattern="^(status_change|document_verification|enrollment|general)$"
    )
    title: Optional[str] = Field(None, max_length=255)
    message: str = Field(..., min_length=1)


class NotificationCreate(NotificationBase):
    applicant_id: int = Field(..., gt=0)
    application_id: Optional[int] = Field(None, gt=0)


class NotificationResponse(NotificationBase):
    id: int
    applicant_id: int
    application_id: Optional[int]
    sent_at: datetime

    class Config:
        from_attributes = True


class NotificationWithDetailsResponse(BaseModel):
    id: int
    applicant_id: int
    applicant_name: str  # ФИО абитуриента
    application_id: Optional[int]
    application_number: Optional[str]  # Номер заявления
    type: str
    title: Optional[str]
    message: str
    sent_at: datetime

    class Config:
        from_attributes = True