# FILE: routers/student.py
# ---------------------------------
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from database import get_db
from models.student import Student
from utils.auth_utils import decode_access_token

router = APIRouter(prefix="/students", tags=["Students"])


# --- Schemas ---
class StudentCreate(BaseModel):
    name: str
    section_id: int

class StudentResponse(BaseModel):
    id: int
    name: str
    section_id: int

    class Config:
        orm_mode = True


# --- Routes ---
@router.post("/", response_model=StudentResponse)
def create_student(request: StudentCreate, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    if token["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can add students")

    student = Student(name=request.name, section_id=request.section_id)
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


@router.get("/", response_model=List[StudentResponse])
def get_students(db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    return db.query(Student).all()
