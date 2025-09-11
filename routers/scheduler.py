# FILE: routers/scheduler.py
# ---------------------------------
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List
from pydantic import BaseModel

from database import get_db
from services.scheduler_engine import generate_timetable
from utils.auth_utils import decode_access_token
from models.timetable_entry import TimetableEntry  # adjust if model name differs

router = APIRouter(prefix="/scheduler", tags=["Scheduler"])


class GenerateRequest(BaseModel):
    week_start_iso: str  # e.g. "2025-09-08" (Monday). If omitted, server's current week will be used.


@router.post("/generate")
def run_scheduler(req: GenerateRequest, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    """
    Admin-only endpoint to generate timetable for the requested week.
    """
    if token["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can run the scheduler")

    try:
        week_start = datetime.fromisoformat(req.week_start_iso)
    except Exception:
        raise HTTPException(status_code=400, detail="week_start_iso must be ISO date like '2025-09-08'")

    result = generate_timetable(db, week_start)
    return result


@router.get("/entries/section/{section_id}", response_model=List[dict])
def get_timetable_for_section(section_id: int, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    """
    Anyone logged in can view timetable for a section.
    """
    rows = db.query(TimetableEntry).filter(TimetableEntry.section_id == section_id).all()
    # simple serializable format:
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
