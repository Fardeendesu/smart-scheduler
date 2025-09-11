# FILE: services/fallbac_handler.py
# ---------------------------------
"""
Fallback handler for timetable scheduling.
If PuLP optimization fails or returns infeasible solution,
this service creates a basic greedy timetable to ensure classes are assigned.

Strategy:
  1. Iterate through all sections and their subjects.
  2. For each subject, assign an available teacher (loop through teachers).
  3. If clash occurs, try next available teacher.
  4. If no clash-free teacher is found, assign anyway (relaxed mode).
"""

import logging
from typing import List, Dict
from sqlalchemy.orm import Session
from models.section import Section
from models.subject import Subject
from models.teacher import Teacher
from models.timetable import Timetable

logger = logging.getLogger(__name__)


def is_teacher_available(db: Session, teacher_id: int, day: str, slot: str) -> bool:
    """
    Checks if a teacher is free in a given day+slot.
    """
    exists = db.query(Timetable).filter(
        Timetable.teacher_id == teacher_id,
        Timetable.day_of_week == day,
        Timetable.start_time == slot.split("-")[0]
    ).first()
    return exists is None


def greedy_schedule(db: Session, days: List[str] = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                    slots: List[str] = ["9-10", "10-11", "11-12", "1-2", "2-3", "3-4"]) -> Dict:
    """
    Generate timetable using greedy approach (fallback).
    Returns dictionary {section_id: [Timetable objects]}.
    """

    sections = db.query(Section).all()
    teachers = db.query(Teacher).all()
    subjects = db.query(Subject).all()

    timetable_map: Dict[int, List[Timetable]] = {}

    for section in sections:
        timetable_map[section.id] = []
        subj_list = db.query(Subject).filter(Subject.department_id == section.department_id).all()

        day_index = 0
        slot_index = 0

        for subject in subj_list:
            assigned = False

            for teacher in teachers:
                slot = slots[slot_index % len(slots)]
                day = days[day_index % len(days)]

                if is_teacher_available(db, teacher.id, day, slot):
                    entry = Timetable(
                        section_id=section.id,
                        subject_id=subject.id,
                        teacher_id=teacher.id,
                        day_of_week=day,
                        start_time=slot.split("-")[0],
                        end_time=slot.split("-")[1]
                    )
                    db.add(entry)
                    db.commit()
                    db.refresh(entry)
                    timetable_map[section.id].append(entry)

                    logger.info(f"[Fallback] Assigned Teacher {teacher.id} to Subject {subject.id} "
                                f"in Section {section.id} on {day} {slot}")

                    assigned = True
                    break

            if not assigned:
                # Relaxed mode — assign first teacher regardless of clash
                teacher = teachers[0]
                slot = slots[slot_index % len(slots)]
                day = days[day_index % len(days)]

                entry = Timetable(
                    section_id=section.id,
                    subject_id=subject.id,
                    teacher_id=teacher.id,
                    day_of_week=day,
                    start_time=slot.split("-")[0],
                    end_time=slot.split("-")[1]
                )
                db.add(entry)
                db.commit()
                db.refresh(entry)
                timetable_map[section.id].append(entry)

                logger.warning(f"[Fallback-Relaxed] Forced assignment: Teacher {teacher.id} "
                               f"to Subject {subject.id} in Section {section.id} on {day} {slot}")

            # update slot/day indices
            slot_index += 1
            if slot_index % len(slots) == 0:
                day_index += 1

    return timetable_map


def run_fallback_scheduler(db: Session) -> Dict:
    """
    Public entry point. Called when PuLP scheduler fails.
    """
    logger.warning("PuLP scheduler failed. Running fallback greedy scheduler.")
    return greedy_schedule(db)
