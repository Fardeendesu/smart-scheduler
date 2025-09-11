from pydantic import BaseModel, validator, Field
from datetime import datetime

class TimetableBase(BaseModel):
    section_id: int = Field(..., description="ID of the section/class")
    teacher_id: int = Field(..., description="ID of the assigned teacher")
    subject_id: int = Field(..., description="ID of the subject")
    start_time: datetime
    end_time: datetime

    @validator("end_time")
    def validate_times(cls, v, values):
        if "start_time" in values and v <= values["start_time"]:
            raise ValueError("end_time must be after start_time")
        return v

class TimetableCreate(TimetableBase):
    pass

class Timetable(TimetableBase):
    id: int

    class Config:
        orm_mode = True
