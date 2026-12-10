import pytest

from app.grading import course_result, gpa, summary


@pytest.mark.parametrize(
    "cie1, cie2, see, total, grade, point, status",
    [
        (25, 25, 50, 100, "O", 10, "PASS"),
        (22, 23, 44, 89, "A+", 9, "PASS"),
        (20, 20, 35, 75, "A", 8, "PASS"),
        (10, 10, 20, 40, "P", 4, "PASS"),   # exactly on every threshold
        (9, 10, 45, 64, "F", 0, "FAIL"),    # CIE 19 < 20
        (25, 25, 17, 67, "F", 0, "FAIL"),   # SEE 17 < 18
        (0, 0, 0, 0, "F", 0, "FAIL"),
    ],
)
def test_course_result(cie1, cie2, see, total, grade, point, status):
    r = course_result(cie1, cie2, see)
    assert (r["total"], r["grade"], r["grade_point"], r["status"]) == (total, grade, point, status)
    assert r["percentage"] == total  # total is out of 100
    assert r["max_total"] == 100


def test_gpa_is_credit_weighted_and_counts_failures():
    assert gpa([{"credits": 4, "grade_point": 9}, {"credits": 3, "grade_point": 8}]) == 8.57
    assert gpa([{"credits": 4, "grade_point": 10}, {"credits": 4, "grade_point": 0}]) == 5.0
    assert gpa([]) == 0.0


def test_summary_sgpa_per_semester_and_cgpa():
    courses = [
        {"semester": 3, "credits": 4, **course_result(25, 25, 40)},  # 90 -> O (10)
        {"semester": 4, "credits": 4, **course_result(20, 20, 20)},  # 60 -> B+ (7)
        {"semester": 4, "credits": 2, **course_result(10, 10, 10)},  # SEE 10 < 18 -> F (0)
    ]
    s = summary(courses)
    assert s["sgpa"] == [{"semester": 3, "sgpa": 10.0}, {"semester": 4, "sgpa": 4.67}]
    assert s["cgpa"] == 6.8
    assert s["percentage"] == 60.0
    assert s["backlogs"] == 1
    assert s["credits_earned"] == 8
