# FILE: models/leave_log.py
# ---------------------------------
from sqlalchemy import Column, Integer, ForeignKey, Date, String
from database import Base

class LeaveLog(Base):
    __tablename__ = 'leave_logs'

    id = Column(Integer, primary_key=True, index=True)
    teacher_id = Column(Integer, ForeignKey('teachers.id'), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    leave_type = Column(String, default='casual')  # casual, medical, etc.
    reason = Column(String, nullable=True)
