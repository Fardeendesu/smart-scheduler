# FILE: routers/subject.py
# ---------------------------------
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from database import get_db
from models.subject import Subject
from utils.auth_utils import decode_access_token

router = APIRouter(prefix="/subjects", tags=["Subjects"])


# --- Schemas ---
class SubjectCreate(BaseModel):
    name: str

class SubjectResponse(BaseModel):
    id: int
    name: str

    class Config:
        orm_mode = True


# --- Routes ---
@router.post("/", response_model=SubjectResponse)
def create_subject(request: SubjectCreate, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    if token["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can create subjects")

    subject = Subject(name=request.name)
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject


@router.get("/", response_model=List[SubjectResponse])
def get_subjects(db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    return db.query(Subject).all()
