from pydantic import BaseModel, EmailStr, Field
from typing import Optional

class TeacherBase(BaseModel):
    name: str
    email: Optional[EmailStr]
    phone: Optional[str]

class TeacherCreate(TeacherBase):
    pass

class TeacherUpdate(BaseModel):
    name: Optional[str]
    email: Optional[EmailStr]
    phone: Optional[str]

class TeacherRead(TeacherBase):
    id: int

    class Config:
        orm_mode = True
