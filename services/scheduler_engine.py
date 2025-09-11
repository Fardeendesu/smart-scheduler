# FILE: services/scheduler_engine.py
# ---------------------------------
import pulp
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from typing import List

# Imports use your exact filenames / class names (do NOT change)
from models.teacher import Teacher
from models.section import Section
from models.subject import Subject
from models.leave_log import LeaveLog
from models.timetable import Timetable

# Config - tweak slots/days to match your college
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
SLOTS = ["9-10", "10-11", "11-12", "1-2", "2-3", "3-4"]  # 6 slots/day
DEFAULT_WEEKLY_HOURS = 3
DEFAULT_MAX_LOAD_PER_DAY = 4

def _teacher_on_leave(db: Session, teacher_id: int, week_start_date: datetime) -> bool:
    week_end_date = week_start_date + timedelta(days=6)
    leaves = db.query(LeaveLog).filter(
        LeaveLog.teacher_id == teacher_id,
        LeaveLog.end_date >= week_start_date.date(),
        LeaveLog.start_date <= week_end_date.date()
    ).all()
    return len(leaves) > 0

def generate_timetable(db: Session, week_start: datetime):
    """
    Generate weekly timetable and save into Timetable table.
    Expects your models exactly as named in the project.
    """

    # load data from DB
    teachers: List[Teacher] = db.query(Teacher).all()
    sections: List[Section] = db.query(Section).all()
    subjects: List[Subject] = db.query(Subject).all()

    # subject weekly requirements (fallback to default)
    subj_weekly_hours = {}
    for subj in subjects:
        weekly = getattr(subj, "weekly_hours", None)
        subj_weekly_hours[subj.id] = int(weekly) if weekly else DEFAULT_WEEKLY_HOURS

    # filter out teachers on leave that week
    available_teachers = [t for t in teachers if not _teacher_on_leave(db, t.id, week_start)]

    # teacher qualification mapping (if Teacher.subject_id present, restrict; else allow all)
    teacher_can_teach = {}
    subj_ids = {s.id for s in subjects}
    for t in available_teachers:
        primary = getattr(t, "subject_id", None)
        if primary:
            teacher_can_teach[t.id] = {primary}
        else:
            teacher_can_teach[t.id] = set(subj_ids)

    T = [t.id for t in available_teachers]
    S = [s.id for s in sections]
    Subj = [u.id for u in subjects]
    Days = DAYS
    Slots = SLOTS

    # Build keys for decision variables
    keys = []
    for sec in S:
        for subj in Subj:
            for d in Days:
                for slot in Slots:
                    for t in T:
                        keys.append((sec, subj, d, slot, t))

    prob = pulp.LpProblem("TimetableOptimizer", pulp.LpMaximize)

    # create variables with deterministic names
    var_map = {}
    for sec, subj, d, slot, t in keys:
        name = f"x_s{sec}_subj{subj}_d{d}_slot{slot.replace('-', '_')}_t{t}"
        var_map[(sec, subj, d, slot, t)] = pulp.LpVariable(name, cat="Binary")

    # ---------- CONSTRAINTS ----------

    # 1) Each section has at most one class per day-slot
    for sec in S:
        for d in Days:
            for slot in Slots:
                prob += pulp.lpSum([var_map[(sec, subj, d, slot, t)] for subj in Subj for t in T]) <= 1, \
                        f"sec_{sec}_single_{d}_{slot}"

    # 2) Teacher can't be in two places at the same time
    for t in T:
        for d in Days:
            for slot in Slots:
                prob += pulp.lpSum([var_map[(sec, subj, d, slot, t)] for sec in S for subj in Subj]) <= 1, \
                        f"teach_{t}_single_{d}_{slot}"

    # 3) Teacher daily max load
    for t_obj in available_teachers:
        t = t_obj.id
        max_per_day = getattr(t_obj, "max_load_per_day", None) or DEFAULT_MAX_LOAD_PER_DAY
        for d in Days:
            prob += pulp.lpSum([var_map[(sec, subj, d, slot, t)]
                                for sec in S for subj in Subj for slot in Slots]) <= max_per_day, \
                    f"teach_{t}_maxday_{d}"

    # 4) Teacher qualification constraint
    for key in list(var_map.keys()):
        sec, subj, d, slot, t = key
        if subj not in teacher_can_teach.get(t, set()):
            prob += var_map[key] == 0, f"qual_sec{sec}_subj{subj}_t{t}_{d}_{slot}"

    # 5) Subject weekly coverage per section
    # Policy used: subject required for a section if subject.department_id == section.department_id
    for sec_obj in sections:
        sec = sec_obj.id
        sec_dept = getattr(sec_obj, "department_id", None)
        for subj_obj in subjects:
            subj = subj_obj.id
            subj_dept = getattr(subj_obj, "department_id", None)
            require = False
            if subj_dept and sec_dept and subj_dept == sec_dept:
                require = True
            if getattr(subj_obj, "is_common", False):
                require = True

            if require:
                needed = subj_weekly_hours.get(subj, DEFAULT_WEEKLY_HOURS)
                prob += pulp.lpSum([var_map[(sec, subj, d, slot, t)]
                                    for d in Days for slot in Slots for t in T]) == needed, \
                        f"coverage_sec{sec}_subj{subj}"

    # OBJECTIVE: maximize total scheduled classes (coverage). You can change to balance teacher load later.
    prob += pulp.lpSum([v for v in var_map.values()]), "Maximize_coverage"

    # Solve quietly
    prob.solve(pulp.PULP_CBC_CMD(msg=False))

    # Clear existing timetable entries (simple approach: delete all then reinsert)
    # If you DON'T want full deletion, replace this with selective delete logic matching your data model.
    db.query(Timetable).delete()
    db.commit()

    created = 0
    for key, var in var_map.items():
        val = None
        try:
            val = var.value()
        except Exception:
            val = 0
        if val and float(val) > 0.5:
            sec, subj, d, slot, t = key
            start_str, end_str = slot.split("-")
            entry = Timetable(
                section_id=sec,
                subject_id=subj,
                teacher_id=t,
                day_of_week=d,
                start_time=start_str,
                end_time=end_str
            )
            db.add(entry)
            created += 1

    db.commit()

    return {
        "status": "ok",
        "created_entries": created,
        "sections": len(S),
        "days": len(Days),
        "slots_per_day": len(Slots)
    }
