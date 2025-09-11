# database.py

from utils.db import Base, engine
from models import (
    user, teacher, student, subject, section,
    timetable, leave_log
)

def init_db():
    Base.metadata.create_all(bind=engine)
