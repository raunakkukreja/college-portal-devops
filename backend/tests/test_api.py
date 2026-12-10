import datetime as dt

import jwt
import pytest

from app import security

PROTECTED = ["/marks", "/attendance", "/notices", "/timetable"]


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


# --- authentication -------------------------------------------------------

def test_login_valid(login):
    r = login()
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert len(body["access_token"].split(".")) == 3
    assert body["student"]["usn"] == "1RV22CS001"


def test_login_is_case_insensitive_on_usn(login):
    assert login(usn="1rv22cs002").status_code == 200


@pytest.mark.parametrize("usn, password", [("1RV22CS001", "wrong-password"), ("1RV99XX999", "Student@123")])
def test_login_rejects_bad_credentials(login, usn, password):
    r = login(usn=usn, password=password)
    assert r.status_code == 401
    assert "access_token" not in r.json()


# --- auth guard -----------------------------------------------------------

@pytest.mark.parametrize("path", PROTECTED)
def test_protected_routes_require_token(client, path):
    assert client.get(path).status_code == 401


@pytest.mark.parametrize("path", PROTECTED)
def test_protected_routes_reject_garbage_token(client, path):
    assert client.get(path, headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401


def test_rejects_token_signed_with_other_secret(client):
    token = jwt.encode({"sub": "1RV22CS001"}, "some-other-secret-that-is-long-enough", algorithm="HS256")
    assert client.get("/marks", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_rejects_expired_token(client):
    past = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=2)
    token = jwt.encode({"sub": "1RV22CS001", "exp": past}, security.JWT_SECRET, algorithm="HS256")
    assert client.get("/marks", headers={"Authorization": f"Bearer {token}"}).status_code == 401


# --- marks ----------------------------------------------------------------

def test_marks_breakdown(client, auth):
    r = client.get("/marks", headers=auth)
    assert r.status_code == 200
    body = r.json()
    assert len(body["courses"]) == 7
    for c in body["courses"]:
        assert {"cie1", "cie2", "see", "total", "percentage", "grade", "status"} <= c.keys()
        assert c["total"] == c["cie1"] + c["cie2"] + c["see"]

    daa = next(c for c in body["courses"] if c["code"] == "CS401")
    assert (daa["total"], daa["grade"], daa["status"]) == (93, "O", "PASS")
    assert [s["semester"] for s in body["summary"]["sgpa"]] == [3, 4]
    assert 0 < body["summary"]["cgpa"] <= 10
    assert body["summary"]["backlogs"] == 0


def test_marks_reports_failures(client, login):
    token = login(usn="1RV22CS003").json()["access_token"]
    body = client.get("/marks", headers={"Authorization": f"Bearer {token}"}).json()
    failed = {c["code"] for c in body["courses"] if c["status"] == "FAIL"}
    assert {"CS302", "CS402"} <= failed
    assert body["summary"]["backlogs"] == len(failed)


# --- attendance / notices / timetable -------------------------------------

def test_attendance(client, login):
    token = login(usn="1RV22CS002").json()["access_token"]
    r = client.get("/attendance", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    rows = {a["code"]: a for a in r.json()}
    assert len(rows) == 4
    assert rows["CS403"]["percentage"] == 72.5 and rows["CS403"]["shortage"] is True
    assert rows["CS401"]["shortage"] is False


def test_notices(client, auth):
    r = client.get("/notices", headers=auth)
    assert r.status_code == 200
    notices = r.json()
    assert notices and all(n["title"] and n["category"] for n in notices)
    assert notices == sorted(notices, key=lambda n: n["posted_on"], reverse=True)


def test_timetable(client, auth):
    r = client.get("/timetable", headers=auth)
    assert r.status_code == 200
    entries = r.json()
    assert {e["kind"] for e in entries} == {"class", "exam"}
    assert all(e["course_code"].startswith("CS4") for e in entries)
