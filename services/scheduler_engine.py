# FILE: services/scheduler_engine.py
# ---------------------------------
import pulp
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from typing import List, Tuple

# Import your models - adjust if your filenames/classes differ
from models.teacher import Teacher
from models.section import Section
from models.subject import Subject
from models.leave_log import LeaveLog
from models.timetable_entry import TimetableEntry  # if your model is models.timetable, change this import

# Config / defaults - tweak according to your college
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
SLOTS = ["9-10", "10-11", "11-12", "1-2", "2-3", "3-4"]  # 6 slots/day - change as needed
DEFAULT_WEEKLY_HOURS = 3  # default classes per week per subject if not set in DB
DEFAULT_MAX_LOAD_PER_DAY = 4  # if teacher.max_load_per_day not set

def _teacher_on_leave(db: Session, teacher_id: int, week_start_date: datetime) -> bool:
    """
    Check if the teacher has any leave overlapping the week starting at week_start_date.
    """
    week_end_date = week_start_date + timedelta(days=6)
    leaves = db.query(LeaveLog).filter(
        LeaveLog.teacher_id == teacher_id,
        LeaveLog.end_date >= week_start_date.date(),
        LeaveLog.start_date <= week_end_date.date()
    ).all()
    return len(leaves) > 0

def generate_timetable(db: Session, week_start: datetime):
    """
    Main scheduler. Generates timetable entries for the week starting at `week_start` (a datetime).
    Returns dict with status and stats.
    """
    # fetch data
    teachers: List[Teacher] = db.query(Teacher).filter(Teacher.is_active == True).all()
    sections: List[Section] = db.query(Section).all()
    subjects: List[Subject] = db.query(Subject).all()

    # Precompute subject weekly requirements
    subj_weekly_hours = {}
    for subj in subjects:
        # try attribute 'weekly_hours' if exists else default
        weekly = getattr(subj, "weekly_hours", None)
        subj_weekly_hours[subj.id] = int(weekly) if weekly else DEFAULT_WEEKLY_HOURS

    # remove teachers fully unavailable for that week (on long leave)
    available_teachers = [t for t in teachers if not _teacher_on_leave(db, t.id, week_start)]

    # helper: allowed teacher->subject mapping (teacher qualified for subject)
    # We assume Teacher.subject_id is the primary subject; if None, allow any subject (optional)
    teacher_can_teach = {}
    for t in available_teachers:
        teacher_can_teach[t.id] = set()
        if getattr(t, "subject_id", None):
            teacher_can_teach[t.id].add(t.subject_id)
        else:
            # no primary subject specified -> assume can teach all (or change policy)
            teacher_can_teach[t.id] = {s.id for s in subjects}

    # Build index lists for iteration
    T = [t.id for t in available_teachers]
    S = [s.id for s in sections]
    Subj = [u.id for u in subjects]
    Days = DAYS
    Slots = SLOTS

    # Decision variable: x[(section, subject, day, slot, teacher)] = 1 if assigned
    keys = [(sec, subj, d, slot, t) for sec in S for subj in Subj
            for d in Days for slot in Slots for t in T]

    prob = pulp.LpProblem("TimetableOptimizer", pulp.LpMaximize)

    x = pulp.LpVariable.dicts("x",
                              (("s%s_subj%s_d%s_slot%s_t%s" % (sec, subj, d, slot.replace("-", "_"), t))
                               for (sec, subj, d, slot, t) in keys),
                              lowBound=0, upBound=1, cat="Binary")

    # For easier constraint-building we need mapping from tuple -> var
    var_map = {}
    # recreate mapping using the same generator pattern
    for (sec, subj, d, slot, t), varname in zip(keys, x):
        var_map[(sec, subj, d, slot, t)] = x[varname]

    # ---------- CONSTRAINTS ----------

    # 1) Section can't have more than one class at same day-slot
    for sec in S:
        for d in Days:
            for slot in Slots:
                prob += pulp.lpSum([var_map[(sec, subj, d, slot, t)] for subj in Subj for t in T]) <= 1, \
                        f"section_{sec}_singleclass_{d}_{slot}"

    # 2) Teacher can't be in two places at the same time
    for t in T:
        for d in Days:
            for slot in Slots:
                prob += pulp.lpSum([var_map[(sec, subj, d, slot, t)] for sec in S for subj in Subj]) <= 1, \
                        f"teacher_{t}_singleplace_{d}_{slot}"

    # 3) Teacher daily max load
    for t_obj in available_teachers:
        t = t_obj.id
        max_per_day = getattr(t_obj, "max_load_per_day", None) or DEFAULT_MAX_LOAD_PER_DAY
        for d in Days:
            prob += pulp.lpSum([var_map[(sec, subj, d, slot, t)] for sec in S for subj in Subj for slot in Slots]) <= max_per_day, \
                    f"teacher_{t}_maxperday_{d}"

    # 4) Teachers must be qualified for the subject (or teacher_can_teach mapping)
    for (sec, subj, d, slot, t) in keys:
        if subj not in teacher_can_teach.get(t, set()):
            prob += var_map[(sec, subj, d, slot, t)] == 0, f"teachqual_s{sec}_subj{subj}_t{t}_{d}_{slot}"

    # 5) Each subject should meet weekly required hours for each section that needs it
    #    - We need assignment policy: which sections require which subjects?
    # For now assume all subjects are required for all sections in the same department as subject.department_id == section.department_id
    # If your Section model doesn't have department_id, update logic accordingly.
    for sec_obj in sections:
        sec = sec_obj.id
        sec_dept = getattr(sec_obj, "department_id", None)
        for subj_obj in subjects:
            subj = subj_obj.id
            subj_dept = getattr(subj_obj, "department_id", None)
            # only require subject if department matches OR if subject is marked common (if you have such a flag)
            require = False
            if subj_dept and sec_dept and subj_dept == sec_dept:
                require = True
            # if subject has is_common flag (optional) then also require for all sections
            if getattr(subj_obj, "is_common", False):
                require = True

            if require:
                needed = subj_weekly_hours.get(subj, DEFAULT_WEEKLY_HOURS)
                prob += pulp.lpSum([var_map[(sec, subj, d, slot, t)]
                                    for d in Days for slot in Slots for t in T]) == needed, \
                        f"coverage_sec{sec}_subj{subj}"

    # 6) No double assignment of same subject to same section at same day-slot (already covered by section single class constraint)

    # ---------- OBJECTIVE ----------
    # Maximize total assigned classes (coverage). You can extend objective to balance teacher loads.
    prob += pulp.lpSum([var_map[k] for k in var_map.keys()]), "Maximize_coverage"

    # ---------- SOLVE ----------
    prob.solve(pulp.PULP_CBC_CMD(msg=False))

    # clear previous timetable entries for that week (optional)
    # We assume TimetableEntry has a date or week marker; if not, you may clear all timetable entries first.
    # Here we'll delete entries that fall within week_start..week_end (if you have date fields).
    # Simpler: remove all entries for all sections then re-add. (CAUTION in production)
    db.query(TimetableEntry).delete()
    db.commit()

    created = 0
    for (sec, subj, d, slot, t), var in var_map.items():
        try:
            val = var.value()
        except Exception:
            val = None
        if val and float(val) > 0.5:
            # convert day+slot to start_time and end_time strings if TimetableEntry expects Time objects
            start_str, end_str = slot.split("-")
            entry = TimetableEntry(
                section_id=sec,
                subject_id=subj,
                teacher_id=t,
                day_of_week=d,
                start_time=start_str,  # if column is Time you might cast: datetime.strptime(start_str, "%H").time()
                end_time=end_str
            )
            db.add(entry)
            created += 1

    db.commit()

    return {
        "status": "ok",
        "created_entries": created,
        "total_possible": len(S) * len(Days) * len(Slots)
    }
