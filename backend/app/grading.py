"""Marks, grading and GPA rules (VTU-style 10-point scale).

CIE 1 and CIE 2 are out of 25 each, SEE is scaled to 50, so a course total is out of 100.
A course is passed only if CIE (cie1 + cie2) >= 20, SEE >= 18 and total >= 40.
"""

from collections import defaultdict

CIE_MAX, SEE_MAX = 25, 50
MAX_TOTAL = 2 * CIE_MAX + SEE_MAX
CIE_MIN, SEE_MIN, TOTAL_MIN = 20, 18, 40
ATTENDANCE_MIN = 75.0

# (minimum total, letter grade, grade point)
GRADES = [(90, "O", 10), (80, "A+", 9), (70, "A", 8), (60, "B+", 7), (55, "B", 6), (50, "C", 5), (40, "P", 4)]


def course_result(cie1: int, cie2: int, see: int) -> dict:
    total = cie1 + cie2 + see
    passed = cie1 + cie2 >= CIE_MIN and see >= SEE_MIN and total >= TOTAL_MIN
    grade, point = next(((g, p) for cutoff, g, p in GRADES if total >= cutoff), ("F", 0)) if passed else ("F", 0)
    return {
        "cie1": cie1,
        "cie2": cie2,
        "see": see,
        "total": total,
        "max_total": MAX_TOTAL,
        "percentage": round(total * 100 / MAX_TOTAL, 2),
        "grade": grade,
        "grade_point": point,
        "status": "PASS" if passed else "FAIL",
    }


def gpa(courses: list[dict]) -> float:
    """Credit-weighted grade point average; failed courses count with grade point 0."""
    credits = sum(c["credits"] for c in courses)
    return round(sum(c["credits"] * c["grade_point"] for c in courses) / credits, 2) if credits else 0.0


def summary(courses: list[dict]) -> dict:
    by_semester = defaultdict(list)
    for c in courses:
        by_semester[c["semester"]].append(c)
    return {
        "sgpa": [{"semester": sem, "sgpa": gpa(cs)} for sem, cs in sorted(by_semester.items())],
        "cgpa": gpa(courses),
        "percentage": round(sum(c["total"] for c in courses) * 100 / (MAX_TOTAL * len(courses)), 2) if courses else 0.0,
        "credits_earned": sum(c["credits"] for c in courses if c["status"] == "PASS"),
        "backlogs": sum(c["status"] == "FAIL" for c in courses),
    }
