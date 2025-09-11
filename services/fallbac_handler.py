# services/fallback_handler.py
# ----------------------------------
"""
Fallback Handler: Provides backup scheduling logic when
the main scheduler fails or substitutions are incomplete.

Primary goals:
1. Assign teachers to timetable slots that are unfilled.
2. Ensure minimal conflicts (teacher not double-booked).
3. Respect basic qualifications and availability.
4. Return structured information for service_manager.
"""

from sqlalchemy.orm import Session
from utils.logger import get_logger
from utils.notifier import send_notification

from models.teacher import Teacher
from models.timetable import Timetable
from models.section import Section
from models.subject import Subject

logger = get_logger(__name__)


def find_fallback_teacher(db: Session, section_id: int, subject_id: int, day_of_week: str, slot: str):
    """
    Find a teacher to fill an unassigned timetable slot.
    Simplified logic:
      - Teacher not already assigned at that slot
      - Teacher matches subject if possible
      - Least-loaded teacher preferred
    Returns Teacher object or None.
    """
    teachers = db.query(Teacher).all()
    available_teachers = []

    for t in teachers:
        # Check if teacher already has class at this day/slot
        exists = db.query(Timetable).filter(
            Timetable.teacher_id == t.id,
            Timetable.day_of_week == day_of_week,
            Timetable.start_time == slot.split("-")[0]
        ).first()
        if exists:
            continue
        # Basic qualification check
        if getattr(t, "subject_id", None) == subject_id or getattr(t, "subject_id", None) is None:
            available_teachers.append(t)

    if not available_teachers:
        return None

    # Pick teacher with least current assignments (simplest load balance)
    available_teachers.sort(key=lambda x: len(x.timetables) if hasattr(x, "timetables") else 0)
    return available_teachers[0]


def handle_fallback(db: Session) -> dict:
    """
    Top-level fallback logic:
      - Fill timetable slots with missing teacher assignments
      - Notify assigned teachers
    Returns:
        dict: {status, assigned, failed, notified_teachers}
    """
    result = {
        "status": "success",
        "assigned": [],
        "failed": [],
        "notified_teachers": []
    }

    # Find timetable rows without a teacher
    unassigned_rows = db.query(Timetable).filter(Timetable.teacher_id == None).all()

    for row in unassigned_rows:
        slot = f"{row.start_time}-{row.end_time}" if row.start_time and row.end_time else None
        if not slot:
            logger.warning("Timetable row %s has invalid slot", row.id)
            result["failed"].append(row.id)
            continue

        fallback_teacher = find_fallback_teacher(db, row.section_id, row.subject_id, row.day_of_week, slot)
        if fallback_teacher:
            row.teacher_id = fallback_teacher.id
            db.add(row)
            db.commit()
            db.refresh(row)
            result["assigned"].append({"timetable_id": row.id, "teacher_id": fallback_teacher.id})
            if fallback_teacher.email:
                result["notified_teachers"].append(fallback_teacher.email)
            logger.info("Fallback assigned teacher %s to row %s", fallback_teacher.id, row.id)
        else:
            result["failed"].append(row.id)
            logger.warning("No fallback teacher found for timetable row %s", row.id)

    # Notify teachers who were assigned via fallback
    if result["notified_teachers"]:
        send_notification(
            message="You have been assigned to a timetable slot via fallback.",
            recipients=result["notified_teachers"]
        )

    return result


# -----------------------------
# Optional Standalone Test
# -----------------------------
if __name__ == "__main__":
    from utils.db import get_db
    with get_db() as db:
        output = handle_fallback(db)
        import pprint
        pprint.pprint(output)
