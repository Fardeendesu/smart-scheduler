# utils/resources.py
# ----------------------------------
"""
Shared resources and helper functions for the project.
Used by services (scheduler, prediction engine) and API routes.
"""

from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from models.section import Section
from models.subject import Subject
from models.teacher import Teacher
from models.student import Student
from utils.logger import get_logger

logger = get_logger(__name__)

# -----------------------------
# Database Fetch Helpers
# -----------------------------
def get_all_sections(db: Session) -> List[Section]:
    """Fetch all sections from the database"""
    try:
        return db.query(Section).all()
    except Exception as e:
        logger.error(f"Failed to fetch sections: {e}")
        return []

def get_teacher_subjects(db: Session, teacher_id: int) -> List[Subject]:
    """Fetch all subjects assigned to a teacher"""
    try:
        return db.query(Subject).filter(Subject.teacher_id == teacher_id).all()
    except Exception as e:
        logger.error(f"Failed to fetch subjects for teacher {teacher_id}: {e}")
        return []

def get_students_in_section(db: Session, section_id: int) -> List[Student]:
    """Fetch all students in a section"""
    try:
        return db.query(Student).filter(Student.section_id == section_id).all()
    except Exception as e:
        logger.error(f"Failed to fetch students for section {section_id}: {e}")
        return []

# -----------------------------
# Time Utilities
# -----------------------------
def generate_time_slots(start_hour: int = 8, end_hour: int = 17, slot_minutes: int = 45):
    """
    Generate a list of datetime.time slots for a day.
    Default: 8:00 AM to 5:00 PM, 45-minute slots
    """
    slots = []
    current = datetime.strptime(f"{start_hour}:00", "%H:%M")
    end = datetime.strptime(f"{end_hour}:00", "%H:%M")
    delta = timedelta(minutes=slot_minutes)
    while current < end:
        slots.append((current.time(), (current + delta).time()))
        current += delta
    return slots

# -----------------------------
# Scheduler / Prediction Helpers
# -----------------------------
def get_teacher_load(db: Session, teacher_id: int) -> int:
    """
    Count the number of timetable slots assigned to a teacher.
    Useful for scheduling or prediction engine.
    """
    from models.timetable import Timetable  # import here to avoid circular dependency
    try:
        return db.query(Timetable).filter(Timetable.teacher_id == teacher_id).count()
    except Exception as e:
        logger.error(f"Failed to get load for teacher {teacher_id}: {e}")
        return 0

def get_section_load(db: Session, section_id: int) -> int:
    """Count the number of timetable slots assigned to a section"""
    from models.timetable import Timetable
    try:
        return db.query(Timetable).filter(Timetable.section_id == section_id).count()
    except Exception as e:
        logger.error(f"Failed to get load for section {section_id}: {e}")
        return 0

# -----------------------------
# General Utilities
# -----------------------------
def flatten_list_of_lists(list_of_lists: list) -> list:
    """Flatten a list of lists"""
    return [item for sublist in list_of_lists for item in sublist]

def safe_divide(numerator: float, denominator: float) -> float:
    """Divide safely, return 0 if denominator is zero"""
    return numerator / denominator if denominator != 0 else 0
