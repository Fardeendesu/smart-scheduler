from datetime import date
from pydantic import BaseModel, Field, validator
from typing import Optional

class LeaveLogBase(BaseModel):
    student_id: int = Field(..., description="ID of the student requesting leave")
    start_date: date
    end_date: date
    reason: Optional[str] = Field(None, max_length=500)

    @validator("end_date")
    def end_must_be_after_start(cls, v, values):
        if "start_date" in values and v < values["start_date"]:
            raise ValueError("End date must be after start date")
        return v

class LeaveLogCreate(LeaveLogBase):
    pass

class LeaveLogUpdate(BaseModel):
    start_date: Optional[date]
    end_date: Optional[date]
    reason: Optional[str]

class LeaveLogRead(LeaveLogBase):
    id: int
    approved: bool = False

    class Config:
        orm_mode = True
