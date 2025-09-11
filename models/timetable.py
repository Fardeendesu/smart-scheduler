# FILE: models/timetable_entry.py
# ---------------------------------
from sqlalchemy import Column, Integer, ForeignKey, Time, String
from sqlalchemy.orm import relationship
from database import Base

class TimetableEntry(Base):
    __tablename__ = 'timetable_entries'

    id = Column(Integer, primary_key=True, index=True)
    section_id = Column(Integer, ForeignKey('sections.id'), nullable=False)
    teacher_id = Column(Integer, ForeignKey('teachers.id'), nullable=False)
    subject_id = Column(Integer, ForeignKey('subjects.id'), nullable=False)
    day_of_week = Column(String, nullable=False)   # Example: "Monday", "Tuesday"
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)

    # Relationships
    section = relationship("Section", back_populates="timetable_entries")
    teacher = relationship("Teacher", back_populates="timetable_entries")
    subject = relationship("Subject", back_populates="timetable_entries")
