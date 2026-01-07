from pydantic import BaseModel, Field


class StatusBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    description: str = Field(..., min_length=1, max_length=255)


class StatusCreate(StatusBase):
    pass


class StatusResponse(StatusBase):
    id: int

    class Config:
        from_attributes = True

