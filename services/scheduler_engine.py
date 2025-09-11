# FILE: services/scheduler_engine.py
# ----------------------------------
"""
Scheduler Engine using PuLP optimization.
If PuLP cannot find a feasible solution, fallback greedy scheduler is used.

Exports:
    run_scheduler(db: Session) -> dict
"""

import logging
from sqlalchemy.orm import Session
from pulp import (
    LpProblem,
    LpVariable,
    LpMinimize,
    PULP_CBC_CMD,
    LpStatus,
    lpSum,
)

from models.section import Section
from models.subject import Subject
from models.teacher import Teacher
from models.timetable import Timetable

# ✅ Fallback scheduler import
from services.fallbac_handler import run_fallback_scheduler

logger = logging.getLogger(__name__)


def run_scheduler(db: Session):
    """
    Main scheduler using PuLP optimization.
    Returns:
        dict {
            "status": "success" | "fallback",
            "method": "pulp" | "greedy",
            "details": optional (timetable map if fallback)
        }
    """
    try:
        # --------------------------
        # Fetch data from DB
        # --------------------------
        sections = db.query(Section).all()
        subjects = db.query(Subject).all()
        teachers = db.query(Teacher).all()

        if not sections or not subjects or not teachers:
            raise RuntimeError("Insufficient data to build timetable")

        # Example: define time slots
        days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        slots = ["9-10", "10-11", "11-12", "1-2", "2-3", "3-4"]

        # --------------------------
        # Build optimization problem
        # --------------------------
        problem = LpProblem("TimetableScheduler", LpMinimize)

        # Decision vars: x[section][subject][teacher][day][slot]
        x = {
            (sec.id, subj.id, teacher.id, d, s): LpVariable(
                f"x_{sec.id}_{subj.id}_{teacher.id}_{d}_{s}", 0, 1, cat="Binary"
            )
            for sec in sections
            for subj in subjects
            for teacher in teachers
            for d in days
            for s in slots
        }

        # --------------------------
        # Objective: minimize teacher load imbalance (example)
        # --------------------------
        problem += lpSum(x.values()), "MinimizeImbalance"

        # --------------------------
        # Constraints
        # --------------------------

        # 1️⃣ Each section must get each subject exactly required_hours/week
        for sec in sections:
            for subj in subjects:
                required_hours = subj.weekly_hours or 2  # fallback default
                problem += (
                    lpSum(
                        x[(sec.id, subj.id, teacher.id, d, s)]
                        for teacher in teachers
                        for d in days
                        for s in slots
                    )
                    == required_hours
                ), f"Section_{sec.id}_Subject_{subj.id}_Hours"

        # 2️⃣ A teacher cannot teach 2 sections at the same time
        for teacher in teachers:
            for d in days:
                for s in slots:
                    problem += (
                        lpSum(
                            x[(sec.id, subj.id, teacher.id, d, s)]
                            for sec in sections
                            for subj in subjects
                        )
                        <= 1
                    ), f"Teacher_{teacher.id}_{d}_{s}_NoDoubleBooking"

        # 3️⃣ Each section can only have 1 subject per time slot
        for sec in sections:
            for d in days:
                for s in slots:
                    problem += (
                        lpSum(
                            x[(sec.id, subj.id, teacher.id, d, s)]
                            for subj in subjects
                            for teacher in teachers
                        )
                        <= 1
                    ), f"Section_{sec.id}_{d}_{s}_OneClassAtATime"

        # (Optional future) 4️⃣ Teacher max load/week
        for teacher in teachers:
            max_load = teacher.max_hours or 20
            problem += (
                lpSum(
                    x[(sec.id, subj.id, teacher.id, d, s)]
                    for sec in sections
                    for subj in subjects
                    for d in days
                    for s in slots
                )
                <= max_load
            ), f"Teacher_{teacher.id}_MaxLoad"

        # --------------------------
        # Solve with PuLP
        # --------------------------
        status = problem.solve(PULP_CBC_CMD(msg=0))
        logger.info(f"PuLP solver status: {LpStatus[status]}")

        if LpStatus[status] != "Optimal":
            raise RuntimeError("No feasible solution found by PuLP")

        # --------------------------
        # Store solution in DB
        # --------------------------
        db.query(Timetable).delete()  # clear old timetable

        for sec in sections:
            for subj in subjects:
                for teacher in teachers:
                    for d in days:
                        for s in slots:
                            if (
                                x[(sec.id, subj.id, teacher.id, d, s)].value()
                                and x[(sec.id, subj.id, teacher.id, d, s)].value() == 1
                            ):
                                entry = Timetable(
                                    section_id=sec.id,
                                    subject_id=subj.id,
                                    teacher_id=teacher.id,
                                    day=d,
                                    slot=s,
                                )
                                db.add(entry)

        db.commit()

        logger.info("✅ PuLP scheduler successfully generated timetable")

        return {
            "status": "success",
            "method": "pulp",
        }

    except Exception as e:
        # --------------------------
        # Fallback to greedy scheduler
        # --------------------------
        logger.error(f"PuLP scheduler failed: {str(e)}")
        logger.warning("⚠️ Switching to fallback greedy scheduler")

        fallback_result = run_fallback_scheduler(db)
        return {
            "status": "fallback",
            "method": "greedy",
            "details": fallback_result,
        }
