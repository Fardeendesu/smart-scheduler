# FILE: models/student.py
# ---------------------------------
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class Student(Base):
    __tablename__ = 'students'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    roll_number = Column(String, unique=True, nullable=False)
    section_id = Column(Integer, ForeignKey('sections.id'), nullable=False)

    # Relationships
    section = relationship("Section", back_populates="students")
