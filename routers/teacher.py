# FILE: routers/teacher.py
# ---------------------------------
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from database import get_db
from models.teacher import Teacher
from utils.auth_utils import decode_access_token

router = APIRouter(prefix="/teachers", tags=["Teachers"])


# --- Schemas ---
class TeacherCreate(BaseModel):
    name: str

class TeacherResponse(BaseModel):
    id: int
    name: str

    class Config:
        orm_mode = True


# --- Routes ---
@router.post("/", response_model=TeacherResponse)
def create_teacher(request: TeacherCreate, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    if token["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can add teachers")

    teacher = Teacher(name=request.name)
    db.add(teacher)
    db.commit()
    db.refresh(teacher)
    return teacher


@router.get("/", response_model=List[TeacherResponse])
def get_teachers(db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    return db.query(Teacher).all()
