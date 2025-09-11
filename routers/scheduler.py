# FILE: routers/scheduler.py
# ---------------------------------
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
from typing import List

from database import get_db
from services.scheduler_engine import generate_timetable
from utils.auth_utils import decode_access_token
from models.timetable import Timetable

router = APIRouter(prefix="/scheduler", tags=["Scheduler"])


class GenerateRequest(BaseModel):
    week_start_iso: str  # e.g. "2025-09-08"

@router.post("/generate")
def run_scheduler(req: GenerateRequest, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    if token.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can run the scheduler")

    try:
        week_start = datetime.fromisoformat(req.week_start_iso)
    except Exception:
        raise HTTPException(status_code=400, detail="week_start_iso must be ISO date like '2025-09-08'")

    result = generate_timetable(db, week_start)
    return result


@router.get("/entries/section/{section_id}", response_model=List[dict])
def get_timetable_for_section(section_id: int, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    # anyone authenticated can read
    rows = db.query(Timetable).filter(Timetable.section_id == section_id).all()
    out = []
    for r in rows:
        out.append({
            "id": r.id,
            "section_id": r.section_id,
            "subject_id": r.subject_id,
            "teacher_id": r.teacher_id,
            "day_of_week": r.day_of_week,
            "start_time": str(r.start_time),
            "end_time": str(r.end_time)
        })
    return out
