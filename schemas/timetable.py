from pydantic import BaseModel
from datetime import datetime

class TimetableBase(BaseModel):
    section_id: int
    teacher_id: int
    subject_id: int
    start_time: datetime
    end_time: datetime

class TimetableCreate(TimetableBase):
    pass

class Timetable(TimetableBase):
    id: int

    class Config:
        orm_mode = True
