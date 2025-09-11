# FILE: models/subject.py
# ---------------------------------
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class Subject(Base):
    __tablename__ = 'subjects'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)          # Example: "Data Structures"
    code = Column(String, unique=True, nullable=False)  # Example: "CSE201"
    department_id = Column(Integer, ForeignKey('departments.id'), nullable=False)

    # Relationships
    department = relationship("Department", back_populates="subjects")
    teachers = relationship("Teacher", back_populates="subject")
    timetable_entries = relationship("TimetableEntry", back_populates="subject")
