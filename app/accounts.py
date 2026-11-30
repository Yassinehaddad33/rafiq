"""Email + password accounts for patients and clinicians, and the invite code that links them.

A successful sign-in returns the profile's access token, which the existing role checks in
main.py already understand. Passwords are stored as salted scrypt hashes, never in clear.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets

from . import db

ROLES = ("patient", "clinician")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CODE_CHARS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # no 0/O, 1/I/L: easy to read out loud
_SCRYPT = {"n": 2 ** 14, "r": 8, "p": 1}


class AccountError(ValueError):
    pass


def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    return f"scrypt${salt.hex()}${hashlib.scrypt(pw.encode(), salt=salt, **_SCRYPT).hex()}"


def check_password(pw: str, stored: str) -> bool:
    try:
        _, salt, digest = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), **_SCRYPT).hex()
    except ValueError:
        return False
    return hmac.compare_digest(got, digest)


def new_invite_code() -> str:
    while True:
        code = "".join(secrets.choice(CODE_CHARS) for _ in range(6))
        if not db.clinician_by_code(code):
            return code


def create(email: str, password: str, role: str, name: str, age: int | None = None, city: str | None = None,
           language: str = "ar") -> dict:
    email, name = (email or "").strip().lower(), (name or "").strip()
    if not EMAIL_RE.match(email) or len(email) > 254:
        raise AccountError("Please enter a valid email address.")
    if len(password or "") < 8:
        raise AccountError("The password needs at least 8 characters.")
    if role not in ROLES:
        raise AccountError("Choose patient or doctor.")
    if not name:
        raise AccountError("Please enter your name.")
    if db.get_user(email):
        raise AccountError("An account with this email already exists. Sign in instead.")
    token = secrets.token_urlsafe(24)
    pid = db.new_id("clin" if role == "clinician" else "pat")
    db.add_user(email, hash_password(password), role, pid)   # first: the unique email guards double sign-ups
    if role == "clinician":
        db.upsert_clinician(pid, name, token, new_invite_code())
    else:
        db.upsert_patient({"id": pid, "display_name": name, "age": age, "city": city, "language": language,
                           "token": token, "plan": None, "plan_status": "none", "fictional": 0})
    return {"token": token, "role": role, "id": pid}


def sign_in(email: str, password: str) -> dict:
    user = db.get_user(email or "")
    ok = check_password(password or "", user["password_hash"] if user else hash_password("timing-dummy"))
    if not user or not ok:
        raise AccountError("Email or password is not right.")
    prof = db.get_clinician(user["profile_id"]) if user["role"] == "clinician" else db.get_patient(user["profile_id"])
    if not prof:
        raise AccountError("This account is incomplete. Please create it again.")
    return {"token": prof["token"], "role": user["role"], "id": prof["id"]}


def link_with_code(patient_id: str, code: str) -> dict:
    c = db.clinician_by_code((code or "").strip().upper())
    if not c:
        raise AccountError("No doctor has this code. Check it with your doctor.")
    db.link(c["id"], patient_id)
    return {"id": c["id"], "display_name": c["display_name"]}
