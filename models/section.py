# FILE: models/section.py
# ---------------------------------
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class Section(Base):
    __tablename__ = 'sections'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)   # Example: "A", "B", "C"
    department_id = Column(Integer, ForeignKey('departments.id'), nullable=False)

    # Relationships
    department = relationship("Department", back_populates="sections")
    students = relationship("Student", back_populates="section")
    timetable_entries = relationship("TimetableEntry", back_populates="section")
