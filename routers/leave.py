# FILE: routers/leave.py
# ---------------------------------
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
from datetime import date

from database import get_db
from models.leave_log import LeaveLog
from utils.auth_utils import decode_access_token

router = APIRouter(prefix="/leave", tags=["Leave"])

# --- Schemas defined here ---
class LeaveRequest(BaseModel):
    start_date: date
    end_date: date
    reason: str

class LeaveResponse(BaseModel):
    id: int
    teacher_id: int
    start_date: date
    end_date: date
    reason: str
    status: str

    class Config:
        orm_mode = True


# --- Routes ---
@router.post("/apply", response_model=LeaveResponse)
def apply_leave(request: LeaveRequest, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    """
    Teacher applies for leave.
    """
    if token["role"] != "teacher":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only teachers can apply for leave")

    leave = LeaveLog(
        teacher_id=int(token["sub"]),
        start_date=request.start_date,
        end_date=request.end_date,
        reason=request.reason,
        status="pending"
    )
    db.add(leave)
    db.commit()
    db.refresh(leave)
    return leave


@router.get("/my-leaves", response_model=List[LeaveResponse])
def get_my_leaves(db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    """
    Teacher views their own leave history.
    """
    if token["role"] != "teacher":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only teachers can view their leaves")

    leaves = db.query(LeaveLog).filter(LeaveLog.teacher_id == int(token["sub"])).all()
    return leaves


@router.get("/all", response_model=List[LeaveResponse])
def get_all_leaves(db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    """
    Admin views all leave applications.
    """
    if token["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can view all leaves")

    return db.query(LeaveLog).all()


@router.put("/update/{leave_id}", response_model=LeaveResponse)
def update_leave_status(leave_id: int, status: str, db: Session = Depends(get_db), token: dict = Depends(decode_access_token)):
    """
    Admin approves/rejects a leave.
    """
    if token["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can update leave status")

    leave = db.query(LeaveLog).filter(LeaveLog.id == leave_id).first()
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")

    leave.status = status
    db.commit()
    db.refresh(leave)
    return leave
