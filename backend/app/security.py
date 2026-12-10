import datetime as dt
import os
import secrets

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import Student, get_db

APP_ENV = os.getenv("APP_ENV") or "development"
JWT_SECRET = os.getenv("JWT_SECRET") or ""
JWT_ALGORITHM = "HS256"
TOKEN_TTL = dt.timedelta(hours=1)

if not JWT_SECRET or JWT_SECRET == "change-me":
    if APP_ENV == "production":
        raise RuntimeError("JWT_SECRET must be set to a strong random value when APP_ENV=production")
    # Non-production fallback: random per-process secret (tokens are invalidated on restart).
    JWT_SECRET = secrets.token_urlsafe(48)


def hash_password(password: str) -> str:
    # bcrypt only looks at the first 72 bytes; truncate explicitly so long inputs never raise.
    return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode()[:72], password_hash.encode())


# Checked against when the USN is unknown so response time doesn't reveal which USNs exist.
DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


def create_token(usn: str) -> str:
    now = dt.datetime.now(dt.timezone.utc)
    return jwt.encode({"sub": usn, "iat": now, "exp": now + TOKEN_TTL}, JWT_SECRET, algorithm=JWT_ALGORITHM)


bearer = HTTPBearer(auto_error=False)


def current_student(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> Student:
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "Not authenticated", headers={"WWW-Authenticate": "Bearer"}
    )
    if creds is None:
        raise unauthorized
    try:
        usn = jwt.decode(creds.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])["sub"]
    except (jwt.PyJWTError, KeyError):
        raise unauthorized
    student = db.scalar(select(Student).where(Student.usn == usn))
    if student is None:
        raise unauthorized
    return student
