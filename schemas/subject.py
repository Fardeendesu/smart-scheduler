from pydantic import BaseModel, Field
from typing import Optional

class SubjectBase(BaseModel):
    name: str
    code: str
    credits: int

class SubjectCreate(SubjectBase):
    pass

class SubjectUpdate(BaseModel):
    name: Optional[str]
    code: Optional[str]
    credits: Optional[int]

class SubjectRead(SubjectBase):
    id: int

    class Config:
        orm_mode = True
