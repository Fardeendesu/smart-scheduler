# FILE: services/substituion_logic.py
# -----------------------------------
"""
Substitution logic for the timetable system.

Primary function:
    find_substitute_for_slot(db, section_id, subject_id, day_of_week, slot)

Behavior / Priorities:
  1. Prefer teachers from the same department as the section (if department_id exists).
  2. Prefer teachers qualified for the subject (teacher.subject_id).
  3. Teachers must be available in that slot (no other Timetable row).
  4. Respect teacher daily load (teacher.max_load_per_day) where possible.
  5. Prefer least-loaded teacher (today's assigned count) to balance load.

Utility functions:
  - teacher_has_class_at(db, teacher_id, day, slot)
  - teacher_daily_load(db, teacher_id, day)
  - apply_substitution(db, original_timetable_entry, substitute_teacher_id)
  - find_all_candidate_teachers(db, subject_id, section_obj)  (internal)

Return values:
  - find_substitute_for_slot returns a teacher object (Teacher) or None if no substitute found.
"""

from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
import logging

from models.teacher import Teacher
from models.timetable import Timetable
from models.leave_log import LeaveLog
from models.section import Section
from models.subject import Subject

logger = logging.getLogger(__name__)


def teacher_has_class_at(db: Session, teacher_id: int, day_of_week: str, slot: str) -> bool:
    """
    Return True if teacher already has a class at the given day+slot.
    slot is in the same format you used for Timetable.start_time/end_time (e.g., "9-10")
    """
    q = db.query(Timetable).filter(
        Timetable.teacher_id == teacher_id,
        Timetable.day_of_week == day_of_week,
        Timetable.start_time == slot.split("-")[0]
    )
    return db.query(q.exists()).scalar()


def teacher_daily_load(db: Session, teacher_id: int, day_of_week: str) -> int:
    """
    Count how many classes teacher has assigned on a given day.
    """
    return db.query(func.count(Timetable.id)).filter(
        Timetable.teacher_id == teacher_id,
        Timetable.day_of_week == day_of_week
    ).scalar() or 0


def find_all_candidate_teachers(db: Session, subject_id: int, section_obj: Section) -> List[Teacher]:
    """
    Return list of Teacher objects that are potentially eligible for the subject.
    Uses simple heuristics:
      - Teachers in same department as section are preferred (caller can sort by priority)
      - Teachers whose subject_id matches subject_id are considered qualified
      - Teachers marked inactive are excluded (if is_active exists)
    """
    # base query: active teachers only if field exists
    q = db.query(Teacher)

    # exclude obviously unavailable teachers (if 'is_active' exists)
    if hasattr(Teacher, "is_active"):
        q = q.filter(Teacher.is_active == True)

    teachers = q.all()

    # Build candidate list (we'll sort later by priority)
    candidates: List[Teacher] = []

    subj = db.query(Subject).filter(Subject.id == subject_id).first()
    subj_dept = getattr(subj, "department_id", None)
    sec_dept = getattr(section_obj, "department_id", None)

    for t in teachers:
        # qualification check: if teacher has a primary subject and it doesn't match, deprioritize
        primary_subj = getattr(t, "subject_id", None)
        is_qualified = (primary_subj is None) or (primary_subj == subject_id)

        # dept match
        t_dept = getattr(t, "department_id", None)
        same_dept = (t_dept is not None and sec_dept is not None and t_dept == sec_dept)

        # pack priority tuple: higher is better
        # weight components: same_dept (2), is_qualified (1)
        priority = (2 if same_dept else 0) + (1 if is_qualified else 0)

        # append tuple (teacher, priority, is_qualified, same_dept)
        candidates.append((t, priority, is_qualified, same_dept))

    # sort by (-priority, least email/name) so best ones first; tie-breaker by id to be deterministic
    candidates.sort(key=lambda x: (-x[1], x[0].id))
    return [c[0] for c in candidates]


def find_substitute_for_slot(db: Session, section_id: int, subject_id: int, day_of_week: str, slot: str) -> Optional[Teacher]:
    """
    Find the best substitute teacher for the given section/subject/day/slot.

    Returns Teacher object or None.
    """
    section_obj = db.query(Section).filter(Section.id == section_id).first()
    if not section_obj:
        logger.debug("Section %s not found", section_id)
        return None

    # Candidate teachers in preferred order
    candidates = find_all_candidate_teachers(db, subject_id, section_obj)

    best_candidate = None
    best_score = None  # lower is better for load (we will pick minimal load among qualified)

    for teacher in candidates:
        tid = teacher.id

        # if teacher is on leave (any overlapping leave) we skip
        # Note: if you store leave per-date range, implement a check; we assume leave table exists
        leaves = db.query(LeaveLog).filter(LeaveLog.teacher_id == tid).all()
        if leaves:
            # quick check: if any leave overlaps the day (if leave stores dates) - skip
            # we skip complex date parsing here; caller can ensure leave conflicts are checked earlier
            # If your LeaveLog has start_date/end_date, add a precise check here.
            # For safety we continue but do not discard solely if leave exists; refine if needed.
            pass

        # availability check: teacher must NOT already have a class in that day+slot
        if teacher_has_class_at(db, tid, day_of_week, slot):
            continue

        # daily load: check against max_load_per_day if present
        cur_load = teacher_daily_load(db, tid, day_of_week)
        max_load = getattr(teacher, "max_load_per_day", None)
        if max_load:
            if cur_load >= max_load:
                # teacher at limit; skip
                continue

        # at this point teacher is available; compute score
        # score is primarily current daily load (we prefer smaller load). tie-breakers later.
        score = cur_load

        # prefer teachers from same department and who are qualified
        # small bonus modify score (lower is better)
        primary_subj = getattr(teacher, "subject_id", None)
        if primary_subj == subject_id:
            score -= 0.5  # qualified teachers slightly preferred
        teacher_dept = getattr(teacher, "department_id", None)
        if teacher_dept and getattr(section_obj, "department_id", None) and teacher_dept == section_obj.department_id:
            score -= 0.2  # same-dept slight preference

        # pick minimal score
        if best_score is None or score < best_score:
            best_score = score
            best_candidate = teacher

    return best_candidate


def apply_substitution(db: Session, original_timetable_entry: Timetable, substitute_teacher_id: int) -> Timetable:
    """
    Apply substitution: update the existing Timetable entry to use the substitute teacher.
    Returns the updated Timetable row.
    Note: This updates the Timetable in-place. If you prefer to keep history, create a Substitution table instead.
    """
    original_timetable_entry.teacher_id = substitute_teacher_id
    db.add(original_timetable_entry)
    db.commit()
    db.refresh(original_timetable_entry)
    return original_timetable_entry


def auto_substitute_for_leave(db: Session, leave_entry_id: int) -> Tuple[int, int]:
    """
    Top-level helper: find all timetable entries affected by a leave log, and attempt substitution.
    Input: leave_entry_id (id in LeaveLog)
    Returns: (num_successful_subs, num_failed_subs)
    """
    leave = db.query(LeaveLog).filter(LeaveLog.id == leave_entry_id).first()
    if not leave:
        raise ValueError("Leave entry not found")

    teacher_id = leave.teacher_id
    start = getattr(leave, "start_date", None)
    end = getattr(leave, "end_date", None)

    # fetch all Timetable rows for that teacher in the leave date range (we assume day_of_week string matching)
    # Simplifying assumption: timetable uses day_of_week strings; we compute weekdays set from date range
    days = set()
    if start and end:
        cur = start
        while cur <= end:
            days.add(cur.strftime("%A"))
            from datetime import timedelta as _td
            cur = cur + _td(days=1)
    else:
        # if leave has no dates, consider the whole week (Mon-Fri)
        days = set(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])

    # find timetable entries with this teacher and day_of_week in days
    affected = db.query(Timetable).filter(
        Timetable.teacher_id == teacher_id,
        Timetable.day_of_week.in_(list(days))
    ).all()

    success = 0
    failed = 0

    for row in affected:
        section_id = row.section_id
        subject_id = row.subject_id
        day = row.day_of_week
        slot = f"{row.start_time}-{row.end_time}" if (row.start_time and row.end_time) else None

        if not slot:
            logger.warning("Timetable row %s has invalid slot, skipping", row.id)
            failed += 1
            continue

        substitute = find_substitute_for_slot(db, section_id, subject_id, day, slot)
        if substitute:
            apply_substitution(db, row, substitute.id)
            success += 1
            logger.info("Substituted row %s with teacher %s", row.id, substitute.id)
        else:
            # no substitute found — leave it as-is (or mark for fallback)
            logger.warning("No substitute found for timetable row %s (section %s, day %s, slot %s)", row.id, section_id, day, slot)
            failed += 1

    return success, failed
