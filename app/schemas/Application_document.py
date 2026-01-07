from datetime import datetime
from pydantic import BaseModel, Field


class ApplicationDocumentBase(BaseModel):
    document_type: str = Field(..., pattern="^(passport|diploma|photo|medical_certificate|other)$")
    file_name: str = Field(..., min_length=1, max_length=255)
    file_path: str = Field(..., min_length=1, max_length=500)
    verification_status: str = Field(default="pending", pattern="^(pending|verified|rejected)$")


class ApplicationDocumentResponse(ApplicationDocumentBase):
    id: int
    application_id: int
    uploaded_at: datetime

    class Config:
        from_attributes = True


class ApplicationDocumentWithDetailsResponse(BaseModel):
    id: int
    application_id: int
    application_number: str
    applicant_name: str
    document_type: str
    file_name: str
    file_path: str
    verification_status: str
    uploaded_at: datetime

    class Config:
        from_attributes = True
