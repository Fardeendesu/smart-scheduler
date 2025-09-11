import pytest
from datetime import datetime, timedelta
from schemas import Timetable, TimetableCreate

# Sample data for testing
def sample_timetable_data():
    now = datetime.now()
    return TimetableCreate(
        section_id=1,
        teacher_id=1,
        subject_id=1,
        start_time=now,
        end_time=now + timedelta(hours=1)
    )

# Test creation of timetable
def test_create_timetable():
    data = sample_timetable_data()
    
    timetable = Timetable(
        id=1,
        section_id=data.section_id,
        teacher_id=data.teacher_id,
        subject_id=data.subject_id,
        start_time=data.start_time,
        end_time=data.end_time
    )

    assert timetable.id == 1
    assert timetable.section_id == 1
    assert timetable.teacher_id == 1
    assert timetable.subject_id == 1
    assert timetable.end_time > timetable.start_time

# Test overlapping schedules
def test_overlapping_timetable():
    now = datetime.now()
    t1 = TimetableCreate(section_id=1, teacher_id=1, subject_id=1,
                         start_time=now, end_time=now + timedelta(hours=2))
    t2 = TimetableCreate(section_id=1, teacher_id=1, subject_id=2,
                         start_time=now + timedelta(hours=1), end_time=now + timedelta(hours=3))
    
    # Simple overlap check
    overlap = max(t1.start_time, t2.start_time) < min(t1.end_time, t2.end_time)
    
    assert overlap is True
