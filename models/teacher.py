# FILE: models/teacher.py
# ---------------------------------
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class Teacher(Base):
    __tablename__ = 'teachers'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    department_id = Column(Integer, ForeignKey('departments.id'), nullable=False)
    subject_id = Column(Integer, ForeignKey('subjects.id'), nullable=True)

    # Relationships
    department = relationship("Department", back_populates="teachers")
    subject = relationship("Subject", back_populates="teachers")
    leave_logs = relationship("LeaveLog", back_populates="teacher")
    timetable_entries = relationship("TimetableEntry", back_populates="teacher")
