# FILE: models/department.py
# ---------------------------------
from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from database import Base

class Department(Base):
    __tablename__ = 'departments'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)   # Example: "CSE", "ECE", "Forensic"

    # Relationships
    sections = relationship("Section", back_populates="department")
    subjects = relationship("Subject", back_populates="department")
    teachers = relationship("Teacher", back_populates="department")
