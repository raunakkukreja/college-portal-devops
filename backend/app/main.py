import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import grading
from .db import Attendance, Base, Course, Mark, Notice, SessionLocal, Student, TimetableEntry, engine, get_db
from .security import DUMMY_HASH, create_token, current_student, verify_password
from .seed import seed


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="College Student Marks & Academic Portal", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in (os.getenv("CORS_ORIGINS") or "http://localhost:5173").split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    usn: str = Field(min_length=1, max_length=20)
    password: str = Field(min_length=1, max_length=128)


def student_info(s: Student) -> dict:
    return {"usn": s.usn, "name": s.name, "branch": s.branch, "semester": s.semester}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/login")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.usn == body.usn.strip().upper()))
    valid = verify_password(body.password, student.password_hash if student else DUMMY_HASH)
    if not (student and valid):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid USN or password")
    return {"access_token": create_token(student.usn), "token_type": "bearer", "student": student_info(student)}


@app.get("/marks")
def marks(student: Student = Depends(current_student), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Mark).join(Mark.course).where(Mark.student_id == student.id).order_by(Course.semester, Course.code)
    )
    courses = [
        {"code": m.course.code, "name": m.course.name, "semester": m.course.semester, "credits": m.course.credits,
         **grading.course_result(m.cie1, m.cie2, m.see)}
        for m in rows
    ]
    return {"student": student_info(student), "courses": courses, "summary": grading.summary(courses)}


@app.get("/attendance")
def attendance(student: Student = Depends(current_student), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Attendance).join(Attendance.course).where(Attendance.student_id == student.id).order_by(Course.code)
    )
    result = []
    for a in rows:
        pct = round(a.attended * 100 / a.total, 2)
        result.append({"code": a.course.code, "name": a.course.name, "attended": a.attended, "total": a.total,
                       "percentage": pct, "shortage": pct < grading.ATTENDANCE_MIN})
    return result


@app.get("/notices")
def notices(_: Student = Depends(current_student), db: Session = Depends(get_db)):
    rows = db.scalars(select(Notice).order_by(Notice.posted_on.desc(), Notice.id))
    return [{"id": n.id, "title": n.title, "body": n.body, "category": n.category,
             "posted_on": n.posted_on.isoformat()} for n in rows]


@app.get("/timetable")
def timetable(student: Student = Depends(current_student), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(TimetableEntry).join(TimetableEntry.course)
        .where(Course.semester == student.semester).order_by(TimetableEntry.id)
    )
    return [{"kind": t.kind, "day": t.day, "start_time": t.start_time, "end_time": t.end_time,
             "course_code": t.course.code, "course_name": t.course.name, "room": t.room} for t in rows]
