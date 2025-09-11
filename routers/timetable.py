# FILE: routers/timetable.py
# ---------------------------------
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from datetime import time

from database import get_db
from models.timetable import Timetable
from utils.auth_utils import decode_access_token

router = APIRouter(prefix="/timetable", tags=["Timetable"])


# --- Schemas ---
class TimetableCreate(BaseModel):
    section_id: int
    subject_id: int
    teacher_id: int
    day_of_week: str
    start_time: time
    end_time: time

class TimetableResponse(BaseModel):
    id: int
    section_id: int
    subject_id: int
    teacher_id: int
    day_of_week: str
    start_time: time
    end_time: time

    class Config:
        orm_mode = True


# --- Routes ---
@router.post("/", response_model=TimetableResponse)
def create_timetable(request: TimetableCreate, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    if token["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can create timetable entries")

    entry = Timetable(**request.dict())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/", response_model=List[TimetableResponse])
def get_timetable(db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    return db.query(Timetable).all()
