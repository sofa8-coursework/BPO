from typing import Optional
from pydantic import BaseModel, Field


class EducationalProgramBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
    faculty: str = Field(..., min_length=1, max_length=255)
    study_form: str = Field(default="full_time", pattern="^(full_time|part_time|remote)$")
    available_places: int = Field(default=25, ge=0)


class EducationalProgramCreate(EducationalProgramBase):
    pass


class EducationalProgramUpdate(BaseModel):
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    faculty: Optional[str] = Field(None, min_length=1, max_length=255)
    study_form: Optional[str] = Field(None, pattern="^(full_time|part_time|remote)$")
    available_places: Optional[int] = Field(None, ge=0)


class EducationalProgramResponse(EducationalProgramBase):
    id: int

    class Config:
        from_attributes = True