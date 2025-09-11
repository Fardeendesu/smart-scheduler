# routers/__init__.py

"""
This package contains all API route modules.
Each router handles one domain (e.g., timetable, users, teachers, etc.).
"""

from .timetable_router import router as timetable_router
from .users_router import router as users_router
from .teachers_router import router as teachers_router
from .students_router import router as students_router
from .predictions_router import router as predictions_router

__all__ = [
    "timetable_router",
    "users_router",
    "teachers_router",
    "students_router",
    "predictions_router"
]
