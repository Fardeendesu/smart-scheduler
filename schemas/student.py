from pydantic import BaseModel, Field, EmailStr
from typing import Optional

class StudentBase(BaseModel):
    name: str
    email: Optional[EmailStr]
    dob: Optional[str]  # could use date
    section_id: int

class StudentCreate(StudentBase):
    pass

class StudentUpdate(BaseModel):
    name: Optional[str]
    email: Optional[EmailStr]
    dob: Optional[str]
    section_id: Optional[int]

class StudentRead(StudentBase):
    id: int

    class Config:
        orm_mode = True
