from pydantic import BaseModel, Field
from typing import Optional

class SectionBase(BaseModel):
    name: str = Field(..., max_length=50)
    grade: str = Field(..., max_length=10)

class SectionCreate(SectionBase):
    pass

class SectionUpdate(BaseModel):
    name: Optional[str]
    grade: Optional[str]

class SectionRead(SectionBase):
    id: int

    class Config:
        orm_mode = True
