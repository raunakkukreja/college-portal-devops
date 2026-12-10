"""Idempotent demo data: 3 students, 2 semesters of courses, attendance, notices, timetable."""

import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import Attendance, Course, Mark, Notice, Student, TimetableEntry
from .security import hash_password

DEMO_PASSWORD = "1234"

COURSES = [  # code, name, credits, semester
    ("CS301", "Data Structures and Applications", 4, 3),
    ("CS302", "Digital Logic Design", 3, 3),
    ("CS303", "Discrete Mathematics", 3, 3),
    ("CS401", "Design and Analysis of Algorithms", 4, 4),
    ("CS402", "Operating Systems", 4, 4),
    ("CS403", "Database Management Systems", 3, 4),
    ("CS404", "Microcontrollers and Embedded Systems", 3, 4),
]

# usn, name, (cie1, cie2, see) per course in COURSES order, (attended, total) per semester-4 course
STUDENTS = [
    ("1MS23AI001", "Aarav Sharma",
     [(22, 23, 44), (20, 21, 40), (23, 22, 45), (24, 23, 46), (21, 22, 41), (22, 24, 43), (19, 20, 38)],
     [(40, 44), (38, 42), (35, 40), (30, 36)]),
    ("1MS23AI002", "Diya Patel",
     [(18, 19, 35), (17, 18, 30), (20, 19, 33), (19, 21, 36), (16, 18, 29), (20, 20, 34), (18, 17, 31)],
     [(36, 44), (33, 42), (29, 40), (27, 36)]),
    ("1MS23AI003", "Rohan Kumar",
     [(12, 14, 20), (10, 9, 15), (15, 14, 22), (13, 15, 24), (8, 10, 12), (14, 13, 19), (11, 12, 21)],
     [(28, 44), (30, 42), (26, 40), (20, 36)]),
]

NOTICES = [
    ("SEE timetable published", "Semester End Examinations for 4th semester begin on 12 Jan 2027. "
     "Hall tickets will be available on the portal from 5 Jan.", "exam", dt.date(2026, 12, 8)),
    ("DBMS mini-project submission", "Submit the DBMS mini-project report and demo video to your lab "
     "instructor by 20 Dec 2026, 5:00 PM.", "lab", dt.date(2026, 12, 5)),
    ("OS lab record deadline", "Completed Operating Systems lab records must be signed by 18 Dec 2026.",
     "lab", dt.date(2026, 12, 3)),
    ("Attendance shortage review", "Students below 75% attendance in any course must meet their proctor "
     "before 15 Dec 2026 to avoid being detained from SEE.", "general", dt.date(2026, 12, 1)),
]

TIMETABLE = [  # kind, day, start, end, course code, room
    ("class", "Monday", "09:00", "10:00", "CS401", "LH-201"),
    ("class", "Monday", "10:00", "11:00", "CS402", "LH-201"),
    ("class", "Tuesday", "09:00", "10:00", "CS403", "LH-202"),
    ("class", "Tuesday", "11:15", "13:15", "CS403", "DB Lab"),
    ("class", "Wednesday", "09:00", "10:00", "CS404", "LH-201"),
    ("class", "Wednesday", "10:00", "11:00", "CS401", "LH-201"),
    ("class", "Thursday", "09:00", "10:00", "CS402", "LH-203"),
    ("class", "Thursday", "14:00", "16:00", "CS402", "OS Lab"),
    ("class", "Friday", "09:00", "10:00", "CS404", "LH-201"),
    ("class", "Friday", "10:00", "11:00", "CS403", "LH-202"),
    ("exam", "2027-01-12", "09:30", "12:30", "CS401", "Exam Hall A"),
    ("exam", "2027-01-15", "09:30", "12:30", "CS402", "Exam Hall A"),
    ("exam", "2027-01-18", "09:30", "12:30", "CS403", "Exam Hall B"),
    ("exam", "2027-01-21", "09:30", "12:30", "CS404", "Exam Hall B"),
]


def seed(db: Session) -> None:
    if db.scalar(select(Student.id).limit(1)) is not None:
        return

    courses = [Course(code=c, name=n, credits=cr, semester=s) for c, n, cr, s in COURSES]
    by_code = {c.code: c for c in courses}
    current = [c for c in courses if c.semester == 4]
    db.add_all(courses)

    password_hash = hash_password(DEMO_PASSWORD)
    for usn, name, marks, attendance in STUDENTS:
        student = Student(usn=usn, name=name, password_hash=password_hash,
                          branch="Artificial Intelligence and Machine Learning", semester=4)
        db.add(student)
        db.flush()
        db.add_all(Mark(student_id=student.id, course=c, cie1=m[0], cie2=m[1], see=m[2])
                   for c, m in zip(courses, marks))
        db.add_all(Attendance(student_id=student.id, course=c, attended=a, total=t)
                   for c, (a, t) in zip(current, attendance))

    db.add_all(Notice(title=t, body=b, category=c, posted_on=d) for t, b, c, d in NOTICES)
    db.add_all(TimetableEntry(kind=k, day=d, start_time=s, end_time=e, course=by_code[code], room=r)
               for k, d, s, e, code, r in TIMETABLE)
    db.commit()
