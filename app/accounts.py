"""Email + password accounts for patients and clinicians, and the invite code that links them.

A successful sign-in returns the profile's access token, which the existing role checks in
main.py already understand. When SUPABASE_URL is set, Supabase Auth owns the passwords and
users.password_hash holds "supabase:<auth user id>"; older scrypt accounts move over on their
next successful sign-in. Without it (tests, offline), passwords are salted scrypt hashes here.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets

import httpx

from . import config, db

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


# ---------- Supabase Auth (GoTrue REST), server side only ----------
SB_PREFIX = "supabase:"


def _sb(path: str, body: dict, admin: bool = False, method: str = "POST") -> dict:
    key = config.SUPABASE_SERVICE_ROLE_KEY if admin else config.SUPABASE_ANON_KEY
    try:
        r = httpx.request(method, f"{config.SUPABASE_URL.rstrip('/')}/auth/v1/{path}", json=body, timeout=10,
                          headers={"apikey": key, "Authorization": f"Bearer {key}"})
    except httpx.HTTPError:
        raise AccountError("The sign-in service is not reachable. Please try again in a minute.")
    d = r.json() if r.content else {}
    if r.status_code >= 400:
        raise AccountError(d.get("error_code") or d.get("error") or "error")
    return d


def _sb_password_ok(email: str, password: str) -> bool:
    try:
        _sb("token?grant_type=password", {"email": email, "password": password})
        return True
    except AccountError as e:
        if str(e) == "email_not_confirmed":
            raise AccountError("Please open the link in the email we sent you, then sign in.")
        if str(e).startswith("The sign-in service"):
            raise
        return False


def _migrate(user: dict, password: str) -> None:
    """Copy a scrypt account into Supabase Auth with the password just checked."""
    try:
        uid = _sb("admin/users", {"email": user["email"], "password": password, "email_confirm": True}, admin=True)["id"]
    except AccountError:
        if not _sb_password_ok(user["email"], password):
            return  # shortcut: email already in Supabase with another password, account stays local until fixed by hand
        uid = "existing"
    db.set_password(user["profile_id"], SB_PREFIX + uid)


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
    stored, confirm = None, False
    if config.SUPABASE_URL:
        try:
            d = _sb("signup", {"email": email, "password": password})
        except AccountError as e:
            msg = {"user_already_exists": "An account with this email already exists. Sign in instead.",
                   "email_exists": "An account with this email already exists. Sign in instead.",
                   "weak_password": "Please choose a stronger password."}.get(str(e))
            raise AccountError(msg or (str(e) if " " in str(e) else "Sign-up did not work. Please try again."))
        confirm = not d.get("access_token")  # no session: Supabase wants the email confirmed first
        stored = SB_PREFIX + (d.get("user") or d)["id"]
    token = secrets.token_urlsafe(24)
    pid = db.new_id("clin" if role == "clinician" else "pat")
    db.add_user(email, stored or hash_password(password), role, pid)   # first: the unique email guards double sign-ups
    if role == "clinician":
        db.upsert_clinician(pid, name, token, new_invite_code())
    else:
        db.upsert_patient({"id": pid, "display_name": name, "age": age, "city": city, "language": language,
                           "token": token, "plan": None, "plan_status": "none", "fictional": 0})
    if confirm:
        return {"confirm_email": True, "role": role, "id": pid}
    return {"token": token, "role": role, "id": pid}


def password_ok(user: dict, password: str) -> bool:
    if user["password_hash"].startswith(SB_PREFIX):
        return bool(config.SUPABASE_URL) and _sb_password_ok(user["email"], password)
    if not check_password(password, user["password_hash"]):
        return False
    if config.SUPABASE_URL:
        _migrate(user, password)
    return True


def set_password(user: dict, password: str) -> None:
    uid = user["password_hash"][len(SB_PREFIX):] if user["password_hash"].startswith(SB_PREFIX) else ""
    if uid and uid != "existing":
        _sb(f"admin/users/{uid}", {"password": password}, admin=True, method="PUT")
    elif uid:
        raise AccountError("Password change is not available for this account yet.")
    else:
        db.set_password(user["profile_id"], hash_password(password))


def sign_in(email: str, password: str) -> dict:
    user = db.get_user(email or "")
    ok = password_ok(user, password or "") if user else check_password(password or "", hash_password("timing-dummy"))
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
