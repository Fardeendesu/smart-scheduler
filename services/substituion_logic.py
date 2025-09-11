# services/substitution_logic.py
# -----------------------------------
"""
Substitution logic for the timetable system.

Primary function:
    auto_substitute_for_leave(db, leave_entry_id)

Behavior / Priorities:
  1. Prefer teachers from the same department as the section.
  2. Prefer teachers qualified for the subject.
  3. Teachers must be available in that slot.
  4. Respect teacher daily load (max_load_per_day).
  5. Prefer least-loaded teacher for balance.

Notifications:
  - Notifies affected teachers automatically when they are assigned.

Returns:
  - auto_substitute_for_leave returns (num_successful_subs, num_failed_subs)
"""

from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import timedelta

from utils.logger import get_logger
from utils.notifier import send_notification

from models.teacher import Teacher
from models.timetable import Timetable
from models.leave_log import LeaveLog
from models.section import Section
from models.subject import Subject

logger = get_logger(__name__)


# -----------------------------
# Helper Functions
# -----------------------------
def teacher_has_class_at(db: Session, teacher_id: int, day_of_week: str, slot: str) -> bool:
    start_time = slot.split("-")[0]
    q = db.query(Timetable).filter(
        Timetable.teacher_id == teacher_id,
        Timetable.day_of_week == day_of_week,
        Timetable.start_time == start_time
    )
    return db.query(q.exists()).scalar()


def teacher_daily_load(db: Session, teacher_id: int, day_of_week: str) -> int:
    return db.query(func.count(Timetable.id)).filter(
        Timetable.teacher_id == teacher_id,
        Timetable.day_of_week == day_of_week
    ).scalar() or 0


def find_all_candidate_teachers(db: Session, subject_id: int, section_obj: Section) -> List[Teacher]:
    q = db.query(Teacher)
    if hasattr(Teacher, "is_active"):
        q = q.filter(Teacher.is_active == True)
    teachers = q.all()
    candidates: List[Tuple[Teacher, float]] = []

    sec_dept = getattr(section_obj, "department_id", None)

    for t in teachers:
        primary_subj = getattr(t, "subject_id", None)
        t_dept = getattr(t, "department_id", None)
        is_qualified = (primary_subj is None) or (primary_subj == subject_id)
        same_dept = (t_dept is not None and sec_dept is not None and t_dept == sec_dept)
        priority = (2 if same_dept else 0) + (1 if is_qualified else 0)
        candidates.append((t, priority))
    # sort descending by priority, tie-breaker by id
    candidates.sort(key=lambda x: (-x[1], x[0].id))
    return [c[0] for c in candidates]


def find_substitute_for_slot(db: Session, section_id: int, subject_id: int, day_of_week: str, slot: str) -> Optional[Teacher]:
    section_obj = db.query(Section).filter(Section.id == section_id).first()
    if not section_obj:
        logger.debug("Section %s not found", section_id)
        return None

    candidates = find_all_candidate_teachers(db, subject_id, section_obj)
    best_candidate = None
    best_score = None

    for teacher in candidates:
        tid = teacher.id
        if teacher_has_class_at(db, tid, day_of_week, slot):
            continue
        cur_load = teacher_daily_load(db, tid, day_of_week)
        max_load = getattr(teacher, "max_load_per_day", None)
        if max_load and cur_load >= max_load:
            continue
        score = cur_load
        if getattr(teacher, "subject_id", None) == subject_id:
            score -= 0.5
        if getattr(teacher, "department_id", None) == getattr(section_obj, "department_id", None):
            score -= 0.2
        if best_score is None or score < best_score:
            best_score = score
            best_candidate = teacher
    return best_candidate


def apply_substitution(db: Session, timetable_entry: Timetable, substitute_teacher_id: int) -> Timetable:
    timetable_entry.teacher_id = substitute_teacher_id
    db.add(timetable_entry)
    db.commit()
    db.refresh(timetable_entry)
    return timetable_entry


# -----------------------------
# Top-Level Substitution for Leave
# -----------------------------
def auto_substitute_for_leave(db: Session, leave_entry_id: int) -> dict:
    leave = db.query(LeaveLog).filter(LeaveLog.id == leave_entry_id).first()
    if not leave:
        raise ValueError("Leave entry not found")

    teacher_id = leave.teacher_id
    start = getattr(leave, "start_date", None)
    end = getattr(leave, "end_date", None)

    days = set()
    if start and end:
        cur = start
        while cur <= end:
            days.add(cur.strftime("%A"))
            cur += timedelta(days=1)
    else:
        days = set(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])

    affected_rows = db.query(Timetable).filter(
        Timetable.teacher_id == teacher_id,
        Timetable.day_of_week.in_(list(days))
    ).all()

    result = {
        "status": "success",
        "substitutions_applied": [],
        "affected_teachers": [],
        "num_failed": 0
    }

    for row in affected_rows:
        slot = f"{row.start_time}-{row.end_time}" if row.start_time and row.end_time else None
        if not slot:
            logger.warning("Invalid slot for row %s, skipping", row.id)
            result["num_failed"] += 1
            continue

        substitute = find_substitute_for_slot(db, row.section_id, row.subject_id, row.day_of_week, slot)
        if substitute:
            apply_substitution(db, row, substitute.id)
            result["substitutions_applied"].append({"timetable_id": row.id, "teacher_id": substitute.id})
            if substitute.email:
                result["affected_teachers"].append(substitute.email)
            logger.info("Substituted row %s with teacher %s", row.id, substitute.id)
        else:
            logger.warning("No substitute found for row %s", row.id)
            result["num_failed"] += 1

    # Send notifications to affected teachers
    if result["affected_teachers"]:
        send_notification(
            message="You have been assigned a substitution in the timetable.",
            recipients=result["affected_teachers"]
        )

    return result


# -----------------------------
# Optional Standalone Test
# -----------------------------
if __name__ == "__main__":
    from utils.db import get_db
    with get_db() as db:
        test_leave_id = 1  # replace with actual leave id for testing
        output = auto_substitute_for_leave(db, test_leave_id)
        import pprint
        pprint.pprint(output)
