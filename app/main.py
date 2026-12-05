"""RAFIK web API and demo app."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import zlib
import logging
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from typing import Literal

from pydantic import BaseModel, Field

from . import accounts, boards, config, conversation, db, labs, llm, meal, memory, push, rules, safety, scheduler, seed, summary, telephony, voice

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")


_ready = {"done": False, "day": None}


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        db.conn()
        seed.seed()
        seed.seed_accounts()
        _ready["done"], _ready["day"] = True, seed.datetime.now(seed.TZ).date()
    except Exception:  # noqa: BLE001  the middleware below retries and reports the reason
        logging.exception("startup failed")
    task = asyncio.create_task(scheduler.run_forever()) if config.SCHEDULER_ENABLED else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="RAFIK", version="0.1.0", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=1024)  # ~250 KB of JS/CSS/i18n is ~70 KB gzipped on a first visit


@app.middleware("http")
async def ensure_ready(request, call_next):
    """Serverless hosts may skip the startup hook: make sure the demo data exists."""
    if not _ready["done"] or _ready["day"] != seed.datetime.now(seed.TZ).date():  # reseed demo data once a day
        try:
            db.conn()
            seed.seed()
            seed.seed_accounts()
        except Exception as e:  # fail safely: say the database is unreachable instead of crashing the function
            logging.exception("startup failed")
            first = str(e).strip().splitlines()[0][:200] if str(e).strip() else ""
            return JSONResponse({"detail": f"database unavailable ({type(e).__name__}: {first})"}, status_code=503)
        _ready["done"], _ready["day"] = True, seed.datetime.now(seed.TZ).date()
    return await call_next(request)
app.include_router(telephony.router)
app.mount("/static", StaticFiles(directory=config.STATIC_DIR), name="static")


# --------------------------------------------------------------------------
# Access control: patients see only their own record; clinicians see their
# patients. Every read and write of a record is written to the audit log.
# --------------------------------------------------------------------------
def actor(x_rafik_token: str | None = Header(default=None), token: str | None = Query(default=None)) -> dict:
    tok = x_rafik_token or token
    if not tok:
        raise HTTPException(401, "missing access token")
    c = db.clinician_by_token(tok)
    if c:
        return {"role": "clinician", "id": c["id"], "name": c["display_name"]}
    p = db.patient_by_token(tok)
    if p:
        return {"role": "patient", "id": p["id"], "name": p["display_name"]}
    raise HTTPException(401, "invalid access token")


def patient_for(pid: str, who: dict, action: str) -> dict:
    p = db.get_patient(pid)
    if not p:
        raise HTTPException(404, "patient not found")
    if who["role"] == "patient" and who["id"] != pid:
        raise HTTPException(403, "patients can only access their own record")
    if who["role"] == "clinician" and not db.is_linked(who["id"], pid):
        raise HTTPException(403, "this patient has not linked their record to you")
    db.audit(f"{who['role']}:{who['id']}", action, pid)
    return p


def public(p: dict) -> dict:
    return {k: v for k, v in p.items() if k != "token"}


def require_clinician(who: dict):
    if who["role"] != "clinician":
        raise HTTPException(403, "clinician access only")


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
@app.get("/")
def index():
    return FileResponse(config.STATIC_DIR / "signin.html")


@app.get("/about")
def about():
    return FileResponse(config.STATIC_DIR / "index.html")


@app.get("/dashboard")
def dashboard_page():
    """The shared dashboard: the same page for the doctor and (read-only) for the patient."""
    return FileResponse(config.STATIC_DIR / "clinician.html")


@app.get("/patient")
def patient_page():
    return FileResponse(config.STATIC_DIR / "patient.html")


@app.get("/clinician")
def clinician_page():
    return FileResponse(config.STATIC_DIR / "clinician.html")


# --------------------------------------------------------------------------
# API
# --------------------------------------------------------------------------
@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse(config.STATIC_DIR / "icons" / "favicon.ico", media_type="image/x-icon")


@app.get("/sw.js", include_in_schema=False)
def service_worker():
    # served from the root so it controls the whole app (needed for notifications on the Home Screen app)
    return FileResponse(config.STATIC_DIR / "sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})


@app.get("/apple-touch-icon.png", include_in_schema=False)
@app.get("/apple-touch-icon-precomposed.png", include_in_schema=False)
def touch_icon():
    return FileResponse(config.STATIC_DIR / "icons" / "apple-touch-icon.png", media_type="image/png")


@app.get("/api/status")
def status():
    ai_status = "configured" if llm.available() else "offline (rule-based fallback, simulated meal detection)"
    return {"ai_status": ai_status,
            "model": llm.model_name() if llm.available() else None, "ai_provider": llm.provider() if llm.available() else None,
            "voice": voice.status(), "voice_streaming": voice.stream_status(),
            "voice_languages": voice.voices_status(),
            "listening": "ElevenLabs speech to text" if voice.stt_enabled() else "browser speech recognition",
            "phone_calls": "twilio" if config.TWILIO_ENABLED else "simulated (in-app call screen)",
            "rules_version": rules.rules()["version"], "foods_version": rules.foods()["version"],
            "timezone": config.TIMEZONE, "local_time": conversation.local_now().strftime("%Y-%m-%d %H:%M")}


@app.get("/api/me")
def me(who: dict = Depends(actor)):
    return who


# --------------------------------------------------------------------------
# Accounts and the doctor-patient link
# --------------------------------------------------------------------------
class SignupBody(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)
    role: Literal["patient", "clinician"]
    name: str = Field(max_length=80)
    age: int | None = Field(default=None, ge=18, le=120)
    city: str | None = Field(default=None, max_length=80)
    language: Literal["ar", "en", "fr"] = "ar"
    invite_code: str | None = Field(default=None, max_length=12)


class SigninBody(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class LinkBody(BaseModel):
    code: str = Field(max_length=12)


@app.post("/api/auth/signup")
def signup(body: SignupBody):
    # shortcut: no rate limit or email verification, add both before real patients sign up
    try:
        out = accounts.create(body.email, body.password, body.role, body.name, body.age, body.city, body.language)
        db.audit(f"{body.role}:{out['id']}", "sign_up", out["id"] if body.role == "patient" else None)
        if body.role == "patient" and body.invite_code:
            doc = accounts.link_with_code(out["id"], body.invite_code)
            db.audit(f"patient:{out['id']}", f"link:{doc['id']}", out["id"])
    except accounts.AccountError as e:
        raise HTTPException(400, str(e))
    return out


@app.post("/api/auth/signin")
def signin(body: SigninBody):
    try:
        return accounts.sign_in(body.email, body.password)
    except accounts.AccountError as e:
        raise HTTPException(401, str(e))


class PasswordBody(BaseModel):
    old_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


@app.post("/api/auth/password")
def change_password(body: PasswordBody, who: dict = Depends(actor)):
    user = db.user_by_profile(who["id"])
    if not user or not accounts.check_password(body.old_password, user["password_hash"]):
        raise HTTPException(401, "The current password is not right.")
    db.set_password(who["id"], accounts.hash_password(body.new_password))
    db.audit(f"{who['role']}:{who['id']}", "change_password", who["id"] if who["role"] == "patient" else None)
    return {"ok": True}


@app.get("/api/links")
def links(who: dict = Depends(actor)):
    if who["role"] == "clinician":
        c = db.get_clinician(who["id"])
        if not c.get("invite_code"):
            db.upsert_clinician(c["id"], c["display_name"], c["token"], accounts.new_invite_code())
            c = db.get_clinician(who["id"])
        return {"invite_code": c["invite_code"], "patients": len(db.patients_of(who["id"]))}
    return {"doctors": db.clinicians_of(who["id"])}


@app.post("/api/links")
def add_link(body: LinkBody, who: dict = Depends(actor)):
    if who["role"] != "patient":
        raise HTTPException(403, "patients link themselves to a doctor with the doctor's code")
    try:
        doc = accounts.link_with_code(who["id"], body.code)
    except accounts.AccountError as e:
        raise HTTPException(400, str(e))
    db.audit(f"patient:{who['id']}", f"link:{doc['id']}", who["id"])
    return doc


@app.delete("/api/links/{other_id}")
def remove_link(other_id: str, who: dict = Depends(actor)):
    """Either side can end the link; the doctor then loses access at once."""
    cid, pid = (who["id"], other_id) if who["role"] == "clinician" else (other_id, who["id"])
    db.unlink(cid, pid)
    db.audit(f"{who['role']}:{who['id']}", f"unlink:{cid}", pid)
    return {"ok": True}


@app.get("/api/rules")
def rule_list():
    return {"version": rules.rules()["version"], "rules": rules.rule_index(), "sources": rules.rules()["sources"]}


@app.get("/safety")
def safety_page():
    """Public verification page: every escalation rule, its source, and the safety tests run live."""
    return FileResponse(config.STATIC_DIR / "safety.html")


@app.get("/api/safety/report")
def safety_report():
    return safety.report()


@app.get("/api/foods")
def food_list():
    return rules.foods()


@app.get("/api/patients")
def list_patients(who: dict = Depends(actor)):
    require_clinician(who)
    db.audit(f"clinician:{who['id']}", "list_patients")
    return [public(p) for p in db.patients_of(who["id"])]


@app.get("/api/patients/{pid}")
def get_patient(pid: str, who: dict = Depends(actor)):
    p = patient_for(pid, who, "view_record")
    out = public(p)
    plan = p.get("plan") or {}
    today = conversation.local_now().date()
    out["today"] = []
    for m in plan.get("medications", []):
        d = rules.dose_for(m, today)
        out["today"].append({"id": m["id"], "name": m["name"], "times": m.get("times", []), "known": d["known"],
                             "dose": d.get("dose"), "unit": d.get("unit"), "taper": d.get("taper"),
                             "is_insulin": m.get("is_insulin", False), "rule_ids": d.get("rule_ids", [])})
    last = db.last_event(pid, "injection")
    ins = next((m for m in plan.get("medications", []) if m.get("is_insulin")), None)
    if ins:
        out["next_injection_site"] = rules.next_injection_site(ins.get("injection_sites", []),
                                                               last["data"]["site"] if last else None)
    # today's doses, for the patient's "My care" screen
    start_local = datetime.combine(today, datetime.min.time(), conversation.TZ).astimezone(timezone.utc).isoformat()
    status = {}
    for e in db.list_events(pid, since_iso=start_local, kind="dose"):
        status[f"{e['data']['med_id']}|{e['data'].get('slot')}"] = e["data"]["status"]
    out["today_doses"] = status
    last = db.last_event(pid, "symptom")
    out["last_checkin"] = {"ts": last["ts"], **last["data"]} if last else None
    out["checkin_times_today"] = scheduler.checkin_times(pid, today.isoformat(), (plan.get("schedule") or {}).get("checkin_windows") or [])
    return out


class PlanBody(BaseModel):
    plan: dict
    language: str | None = None
    phone: str | None = None


@app.put("/api/patients/{pid}/plan")
def put_plan(pid: str, body: PlanBody, who: dict = Depends(actor)):
    patient_for(pid, who, "edit_plan")
    errs = rules.validate_plan(body.plan)
    if errs:
        raise HTTPException(422, {"message": "The plan is incomplete; RAFIK will not use it until these are fixed.", "errors": errs})
    fields = {"plan": body.plan, "plan_entered_by": who["name"]}
    if who["role"] == "clinician":
        fields.update(plan_status="confirmed", confirmed_by=who["name"], confirmed_at=db.now_iso())
    else:
        fields.update(plan_status="unconfirmed", confirmed_by=None, confirmed_at=None)
    if body.language in ("ar", "en", "fr"):
        fields["language"] = body.language
    if body.phone is not None:
        fields["phone"] = body.phone.strip() or None
    db.update_patient(pid, **fields)
    return public(db.get_patient(pid))


@app.post("/api/patients/{pid}/plan/confirm")
def confirm_plan(pid: str, who: dict = Depends(actor)):
    require_clinician(who)
    p = patient_for(pid, who, "confirm_plan")
    if not p.get("plan"):
        raise HTTPException(400, "no plan to confirm")
    errs = rules.validate_plan(p["plan"])
    if errs:
        raise HTTPException(422, {"message": "The plan is incomplete.", "errors": errs})
    db.update_patient(pid, plan_status="confirmed", confirmed_by=who["name"], confirmed_at=db.now_iso())
    return public(db.get_patient(pid))


class AppointmentBody(BaseModel):
    was: dict                      # date and time the editor saw, so a stale screen cannot overwrite a newer change
    date: str
    time: str
    with_: str = Field(alias="with", max_length=120)
    place: str = Field("", max_length=200)
    notes: str = Field("", max_length=500)


@app.put("/api/patients/{pid}/appointments/{idx}")
def edit_appointment(pid: str, idx: int, body: AppointmentBody, who: dict = Depends(actor)):
    """Change an appointment's logistics. Not a prescription, so the plan stays confirmed (like prefs).
    Reminders follow on their own: the scheduler reads the plan on every tick."""
    p = patient_for(pid, who, "appointment_edit")
    plan = p.get("plan") or {}
    appts = plan.get("appointments") or []
    if not 0 <= idx < len(appts):
        raise HTTPException(404, "appointment not found")
    old = appts[idx]
    if (old.get("date"), old.get("time")) != (body.was.get("date"), body.was.get("time")):
        raise HTTPException(409, {"message": "This appointment was changed in the meantime. Please open it again."})
    errs = []
    try:
        if date.fromisoformat(body.date) < conversation.local_now().date():
            errs.append("The date is in the past.")
    except ValueError:
        errs.append("The date is not valid.")
    if not rules.TIME_RE.match(body.time):
        errs.append("The time is not valid.")
    if not body.with_.strip():
        errs.append("Please say who the appointment is with.")
    if errs:
        raise HTTPException(422, {"message": " ".join(errs), "errors": errs})
    new = {**old, "date": body.date, "time": body.time, "with": body.with_.strip(), "place": body.place.strip(), "notes": body.notes.strip()}
    plan["appointments"] = [*appts[:idx], new, *appts[idx + 1:]]
    db.update_patient(pid, plan=plan)
    db.add_event(pid, "appointment_change", {"before": old, "after": new, "by": f"{who['role']}:{who['name']}"})
    return public(db.get_patient(pid))


@app.post("/api/validate-plan")
def validate(body: PlanBody):
    return {"errors": rules.validate_plan(body.plan)}


class ConsentBody(BaseModel):
    accepted: bool


@app.post("/api/patients/{pid}/consent")
def consent(pid: str, body: ConsentBody, who: dict = Depends(actor)):
    p = patient_for(pid, who, "consent" if body.accepted else "withdraw_consent")
    if who["role"] != "patient":
        raise HTTPException(403, "only the patient can give or withdraw consent")
    db.update_patient(pid, consent_at=db.now_iso() if body.accepted else None)
    return public(db.get_patient(p["id"]))


class CallBody(BaseModel):
    kind: str = "pill"                # pill | checkin | lunch
    channel: str | None = None        # web | phone
    med_ids: list[str] | None = None
    slot: str | None = None
    date: str | None = None           # demo only: pretend today is this date (taper stage changes)
    companion: str = "male"           # the companion the person chose in the app: "male" (Rafik) | "female" (Rafika)


@app.post("/api/patients/{pid}/calls")
def create_call(pid: str, body: CallBody, who: dict = Depends(actor)):
    p = patient_for(pid, who, f"start_call:{body.kind}")
    if body.kind not in ("pill", "checkin", "lunch"):
        raise HTTPException(400, "kind must be pill, checkin or lunch")
    if not p.get("consent_at"):
        raise HTTPException(409, "the patient has not consented to calls")
    if not p.get("plan") and body.kind != "checkin":   # a friendly check-in needs no prescription
        raise HTTPException(409, "no plan yet")
    if body.channel == "phone" and not (config.TWILIO_ENABLED and p.get("phone")):
        raise HTTPException(409, "phone calls need Twilio settings and a patient phone number; use channel=web")
    on = date.fromisoformat(body.date) if body.date else None
    c = scheduler.start_call(p, body.kind, slot=body.slot, med_ids=body.med_ids, channel=body.channel or "web", on=on,
                             companion=body.companion)
    return {**c, "snapshot": snapshot(c)}


@app.get("/api/patients/{pid}/calls")
def calls(pid: str, who: dict = Depends(actor), ringing: bool = False):
    patient_for(pid, who, "list_calls")
    if ringing:
        # Without the cron nothing else ends an unanswered call: end stale ones here, so an old call
        # never rings in place of the new one. Newest first.
        cut = (datetime.now(timezone.utc) - timedelta(minutes=scheduler.RING_TIMEOUT_MIN)).isoformat()
        live = []
        for c in db.ringing_calls(pid):
            if c["created_at"] <= cut:
                conversation.mark_missed(c)
            else:
                live.append(c)
        return [{**c, "snapshot": snapshot(c)} for c in reversed(live)]
    return db.list_calls(pid)


CALL_FIELDS = ("id", "patient_id", "kind", "channel", "status", "created_at", "started_at", "ended_at",
               "context", "state", "transcript")


def snapshot(c: dict) -> str:
    """Signed copy of the call, carried by the phone app (header X-Rafik-Call)."""
    raw = base64.urlsafe_b64encode(zlib.compress(json.dumps({k: c.get(k) for k in CALL_FIELDS}).encode())).decode()
    sig = hmac.new(config.SECRET.encode(), raw.encode(), hashlib.sha256).hexdigest()[:32]
    return raw + "." + sig


def _from_snapshot(snap: str | None, cid: str) -> dict | None:
    try:
        raw, sig = (snap or "").rsplit(".", 1)
        good = hmac.new(config.SECRET.encode(), raw.encode(), hashlib.sha256).hexdigest()[:32]
        if not hmac.compare_digest(sig, good):
            return None
        c = json.loads(zlib.decompress(base64.urlsafe_b64decode(raw)))
        return c if c.get("id") == cid else None
    except Exception:
        return None


def _call_for(cid: str, who: dict, snap: str | None = None) -> dict:
    c = db.get_call(cid)
    if not c:
        restored = _from_snapshot(snap, cid)
        if restored:
            db.restore_call(restored)
            c = db.get_call(cid)
    if not c:
        raise HTTPException(404, "call not found")
    if who["role"] == "patient" and who["id"] != c["patient_id"]:
        raise HTTPException(403)
    if who["role"] == "clinician" and not db.is_linked(who["id"], c["patient_id"]):
        raise HTTPException(403)
    return c


@app.get("/api/calls/{cid}")
def get_call(cid: str, who: dict = Depends(actor)):
    return _call_for(cid, who)


class AnswerBody(BaseModel):
    companion: str | None = None      # who answers for the app: "male" (Rafik) | "female" (Rafika)


@app.post("/api/calls/{cid}/answer")
def answer(cid: str, body: AnswerBody | None = None, who: dict = Depends(actor), x_rafik_call: str | None = Header(default=None)):
    c = _call_for(cid, who, x_rafik_call)
    if c["status"] != "ringing":
        raise HTTPException(409, f"call is {c['status']}")
    if body and body.companion in ("male", "female"):   # a scheduled call rings before the app says who is talking
        c["context"]["companion"] = body.companion
    say = conversation.start(c)
    c = db.get_call(cid)
    board = boards.for_turn(c, db.get_patient(c["patient_id"]) or {}, say, None)
    return {"say": say, "ended": False, "lang": c["context"]["lang"], "kind": c["kind"], "step": c["state"].get("step"),
            "context": c["context"], "med_id": (c["state"].get("queue") or [None])[0], "snapshot": snapshot(c),
            "board": board}


class SayBody(BaseModel):
    text: str


@app.post("/api/calls/{cid}/say")
def say(cid: str, body: SayBody, who: dict = Depends(actor), x_rafik_call: str | None = Header(default=None)):
    c = _call_for(cid, who, x_rafik_call)
    if c["status"] != "active":
        raise HTTPException(409, f"call is {c['status']}")
    res = conversation.respond(c, body.text)
    c = db.get_call(cid)
    res["med_id"] = (c["state"].get("queue") or [None])[0]
    res["snapshot"] = snapshot(c)
    return res


@app.post("/api/calls/{cid}/hangup")
def hangup(cid: str, who: dict = Depends(actor), x_rafik_call: str | None = Header(default=None)):
    c = _call_for(cid, who, x_rafik_call)
    conversation.end_call(c)
    return {"ok": True}


@app.post("/api/calls/{cid}/decline")
def decline(cid: str, who: dict = Depends(actor), x_rafik_call: str | None = Header(default=None)):
    c = _call_for(cid, who, x_rafik_call)
    if c["status"] == "ringing":
        conversation.mark_missed(c)
    return {"ok": True}


@app.post("/api/patients/{pid}/meals")
async def meal_photo(pid: str, who: dict = Depends(actor), photo: UploadFile | None = File(default=None),
                     demo: str | None = Form(default=None)):
    p = patient_for(pid, who, "meal_photo")
    data, mt = None, "image/jpeg"
    if photo is not None and not demo:
        data = await photo.read()
        if len(data) > 8 * 1024 * 1024:
            raise HTTPException(413, "photo too large (max 8 MB)")
        mt = photo.content_type if photo.content_type in ("image/jpeg", "image/png", "image/webp", "image/gif") else "image/jpeg"
    return meal.analyze(p, data, mt)


class CorrectBody(BaseModel):
    items: list[dict]


@app.put("/api/patients/{pid}/meals/{eid}")
def meal_correct(pid: str, eid: str, body: CorrectBody, who: dict = Depends(actor)):
    p = patient_for(pid, who, "meal_correct")
    try:
        return meal.correct(p, eid, body.items)
    except KeyError:
        # another server took the photo (serverless host): log the corrected plate here instead
        e = db.add_event(p["id"], "meal", {"items": [], "simulated": False}, [], source="app")
        return meal.correct(p, e["id"], body.items)


@app.post("/api/stt")
async def stt(who: dict = Depends(actor), audio: UploadFile = File(...), lang: str = Form(default="en")):
    """What the patient just said, as text. 503 means: use the browser's speech recognition."""
    data = await audio.read()
    if len(data) > 4_000_000:
        raise HTTPException(413, "recording too long")
    if len(data) < 800:
        return {"text": ""}
    text = await asyncio.to_thread(voice.transcribe, data, audio.filename or "speech.webm",
                                   audio.content_type or "audio/webm", lang)
    if text is None:
        # 503: off for good (key without speech-to-text rights), use the browser; 502: a hiccup, try again
        raise HTTPException(503 if not voice.stt_enabled() else 502, "speech to text unavailable")
    return {"text": text}


class TtsBody(BaseModel):
    text: str
    lang: str = "en"
    timing: bool = False     # also return when each character is spoken (for the face's lip-sync)
    previous_text: str = ""  # the sentences around this one, so an answer spoken in parts keeps one intonation
    next_text: str = ""
    companion: Literal["male", "female"] = "male"   # who speaks: Rafik or Rafika (older pages send nothing: Rafik)


@app.post("/api/tts")
async def tts(body: TtsBody, who: dict = Depends(actor)):
    """Rafik's ElevenLabs voice for one part of an answer.
    503: ElevenLabs is off (no key, bad key, no credits, today's cap): use the browser voice from now on.
    502: it did not answer in time this once: the browser says this part, the next part tries ElevenLabs again.
    422: no ElevenLabs voice set for this language: the browser says this answer (other languages unaffected).
    422 also: an unknown companion. Rafik and Rafika each have their own voice per language."""
    if max(len(body.text), len(body.previous_text), len(body.next_text)) > 2000:
        raise HTTPException(400, "text too long")
    if not voice.voice_for(body.lang, body.companion):
        raise HTTPException(422, f"no ElevenLabs voice set for {body.companion} in {body.lang!r}")
    out = await asyncio.to_thread(voice.synth, body.text, body.lang, body.timing,
                                  body.previous_text, body.next_text, voice.deadline(), body.companion)
    if not out:
        raise HTTPException(503 if not voice.enabled() or voice.over_budget() else 502, voice.status())
    if body.timing:
        return {"audio": base64.b64encode(out[1]).decode(), "alignment": voice.alignment(out[0])}
    return Response(out[1], media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=86400"})


class TtsStreamBody(BaseModel):
    texts: list[str]         # the answer's spoken parts, in order (patient.js speechParts)
    lang: str = "en"
    companion: Literal["male", "female"] = "male"


@app.post("/api/tts/stream")
async def tts_stream(body: TtsStreamBody, who: dict = Depends(actor)):
    """A one-time ticket for the browser to stream one answer with Eleven v4 Turbo (Text to Dialogue
    WebSocket): the URL holds a single-use token, never the API key.
    503: streaming is off or failing: the browser uses /api/tts (per-sentence HTTP voice) instead.
    422: no ElevenLabs voice set for this language: the browser voice says this answer."""
    if not body.texts or len(body.texts) > 40 or any(len(t) > 2000 for t in body.texts) \
            or sum(map(len, body.texts)) > 6000:
        raise HTTPException(400, "text too long")
    if not voice.voice_for(body.lang, body.companion):
        raise HTTPException(422, f"no ElevenLabs voice set for {body.companion} in {body.lang!r}")
    s = await asyncio.to_thread(voice.stream_session, body.texts, body.lang, body.companion)
    if not s:
        raise HTTPException(503, voice.stream_status())
    return JSONResponse(s, headers={"Cache-Control": "no-store"})


HELLO = "Hello, I'm Rafik. I'm here with you, every day."


@app.get("/api/voice/hello")
async def voice_hello():
    """One fixed greeting for the landing page, so anyone can hear Rafik's voice."""
    out = await asyncio.to_thread(voice.synth, HELLO, "en")
    if not out:
        raise HTTPException(503, voice.status())
    return Response(out[1], media_type="audio/mpeg", headers={"Cache-Control": "public, max-age=86400"})


def _voice_sig(key: str, t: str, lang: str, who: str) -> str:
    return hmac.new(config.SECRET.encode(), f"{key}|{t}|{lang}|{who}".encode(), hashlib.sha256).hexdigest()[:32]


def voice_url(key: str, text: str, lang: str, who: str) -> str:
    """Link Twilio plays; carries the signed text so any server instance can make the audio again."""
    from urllib.parse import urlencode
    t = base64.urlsafe_b64encode(text.encode()).decode()
    return f"{config.PUBLIC_BASE_URL}/voice/{key}.mp3?" + urlencode({"t": t, "lang": lang, "who": who, "s": _voice_sig(key, t, lang, who)})


@app.get("/voice/{key}.mp3")
def voice_file(key: str, t: str = "", lang: str = "en", who: str = "male", s: str = ""):
    """Audio already generated for a Twilio call (the key is an unguessable hash)."""
    data = voice.cached(key)
    if not data and t and hmac.compare_digest(s, _voice_sig(key, t, lang, who)):
        # serverless: Twilio's request may reach another instance than the one that made the audio
        out = voice.synth(base64.urlsafe_b64decode(t.encode()).decode(), lang, companion=who)
        data = out[1] if out and out[0] == key else None
    if not data:
        raise HTTPException(404)
    return Response(data, media_type="audio/mpeg")


class PrefsBody(BaseModel):
    language: str | None = None
    family_sharing: bool | None = None


@app.post("/api/patients/{pid}/prefs")
def prefs(pid: str, body: PrefsBody, who: dict = Depends(actor)):
    """Non-medical preferences the patient can change without un-confirming the plan."""
    p = patient_for(pid, who, "prefs")
    if body.language in ("ar", "en", "fr"):
        db.update_patient(pid, language=body.language)
    if body.family_sharing is not None and p.get("plan"):
        plan = p["plan"]
        plan.setdefault("family", {})["sharing"] = body.family_sharing
        db.update_patient(pid, plan=plan)
    return public(db.get_patient(pid))


@app.get("/api/patients/{pid}/memories")
def memories(pid: str, who: dict = Depends(actor)):
    """Non-clinical facts Rafik learned from calls; the patient can review them."""
    patient_for(pid, who, "memories")
    return {"memories": memory.list_memories(pid)}


class MemoryBody(BaseModel):
    status: str


@app.post("/api/patients/{pid}/memories/{eid}")
def memory_status(pid: str, eid: str, body: MemoryBody, who: dict = Depends(actor)):
    patient_for(pid, who, "memory_update")
    try:
        return memory.set_status(pid, eid, body.status)
    except ValueError:
        raise HTTPException(400, "status must be confirmed or rejected")
    except KeyError:
        raise HTTPException(404, "memory not found")


@app.delete("/api/patients/{pid}/memories/{eid}")
def memory_forget(pid: str, eid: str, who: dict = Depends(actor)):
    patient_for(pid, who, "memory_forget")
    try:
        memory.forget(pid, eid)
    except KeyError:
        raise HTTPException(404, "memory not found")
    return {"ok": True}


class NoteBody(BaseModel):
    kind: str
    text: str


@app.post("/api/patients/{pid}/notes")
def add_note(pid: str, body: NoteBody, who: dict = Depends(actor)):
    patient_for(pid, who, f"note:{body.kind}")
    if body.kind not in ("question_for_doctor", "family_message", "shared"):
        raise HTTPException(400, "unknown note kind")
    text = body.text.strip()[:600]
    if not text:
        raise HTTPException(422, "empty note")
    from . import safety
    hit = safety.check(text, use_llm=False)
    e = db.add_event(pid, "note", {"kind": body.kind, "text": text})
    if hit:
        db.add_event(pid, "flag", {"label": hit["label"], "severity": hit["severity"], "utterance": text, "layer": "rules",
                                   "script": hit["script"]}, rule_ids=[h["id"] for h in hit["all"]])
        p = db.get_patient(pid)
        return {"event": e, "escalation": {"id": hit["id"], "label": hit["label"], "severity": hit["severity"],
                                           "script": safety.script_text(hit["script"], p.get("language") or "en", p["plan"])}}
    return {"event": e, "escalation": None}


@app.post("/api/patients/{pid}/lab-report")
async def lab_report(pid: str, who: dict = Depends(actor), photo: UploadFile | None = File(default=None),
                     demo: str | None = Form(default=None)):
    p = patient_for(pid, who, "lab_report")
    data, mt = None, "image/jpeg"
    if photo is not None and not demo:
        data = await photo.read()
        if len(data) > 8 * 1024 * 1024:
            raise HTTPException(413, "file too large (max 8 MB)")
        if photo.content_type == "application/pdf" or data[:5] == b"%PDF-":
            if data[:5] != b"%PDF-":  # the browser's content type is not trusted
                raise HTTPException(415, "not a valid PDF")
            mt = "application/pdf"
        elif data.startswith(b"\xff\xd8\xff"):
            mt = "image/jpeg"
        elif data.startswith(b"\x89PNG\r\n\x1a\n"):
            mt = "image/png"
        elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
            mt = "image/webp"
        else:
            raise HTTPException(415, "This image format isn't supported. Choose a JPG, PNG, or WebP image.")
    return labs.analyze(p, data, mt, demo=bool(demo))


class GlucoseBody(BaseModel):
    text: str


@app.post("/api/patients/{pid}/glucose")
def glucose(pid: str, body: GlucoseBody, who: dict = Depends(actor)):
    p = patient_for(pid, who, "glucose_entry")
    g = rules.parse_glucose(body.text)
    if not g["found"]:
        raise HTTPException(422, "no reading found")
    if g["needs_unit"]:
        raise HTTPException(422, {"message": "Please add the unit: mg/dL, g/L or mmol/L.", "rule_ids": ["GLU-UNIT-01"]})
    ev = rules.evaluate_glucose(g["mg_dl"], p["plan"])
    e = db.add_event(pid, "glucose", {**g, "level": ev["level"], "said": body.text}, rule_ids=ev["rule_ids"] + ["GLU-UNIT-01"])
    if ev["flag"]:
        db.add_event(pid, "flag", {"label": f"Glucose {g['mg_dl']} mg/dL ({ev['level']})",
                                   "severity": "urgent" if ev["level"].startswith("hypo") else "clinician"}, rule_ids=ev["rule_ids"])
    return {"event": e, "evaluation": ev}


class DoseBody(BaseModel):
    med_id: str
    slot: str
    status: Literal["taken", "not_taken", "later"]


@app.post("/api/patients/{pid}/doses")
def log_dose(pid: str, body: DoseBody, who: dict = Depends(actor)):
    """Today's dose answered in the app instead of on a call: the same event a call logs (last answer wins)."""
    p = patient_for(pid, who, "dose_entry")
    if who["role"] != "patient":
        raise HTTPException(403, "only the patient records their own doses")
    med = next((m for m in (p.get("plan") or {}).get("medications", []) if m["id"] == body.med_id), None)
    if not med or body.slot not in (med.get("times") or []):
        raise HTTPException(422, "this dose is not in your plan")
    d = rules.dose_for(med, conversation.local_now().date())
    if not d["known"]:
        raise HTTPException(422, "no prescribed stage for today; please ask your doctor")
    data = {"med_id": med["id"], "med": med["name"], "status": body.status, "slot": body.slot, "dose": d.get("dose"), "unit": d.get("unit")}
    if d.get("taper"):
        data["taper_stage"] = d["taper"]["stage_number"]
    e = db.add_event(pid, "dose", data, rule_ids=d.get("rule_ids", []), source="app")
    instruction = None
    if body.status == "not_taken":   # same as the call: the plan's own wording, and insulin skips go to the doctor
        instruction = rules.loc(med, "missed_dose_instruction", p.get("language") or "ar")
        if med.get("is_insulin"):
            db.add_event(pid, "flag", {"label": "Insulin dose not taken", "severity": "clinician"},
                         rule_ids=["SAFE-INSULIN-SKIP-01"], source="app")
    return {"event": e, "missed_dose_instruction": instruction}


@app.get("/api/patients/{pid}/events")
def events(pid: str, who: dict = Depends(actor), days: int = 14, kind: str | None = None):
    patient_for(pid, who, "view_events")
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    return db.list_events(pid, since_iso=since, kind=kind)


@app.get("/api/patients/{pid}/summary")
def get_summary(pid: str, who: dict = Depends(actor), days: int = 14):
    p = patient_for(pid, who, "view_summary")
    return summary.build(p, days=max(1, min(days, 60)))


@app.get("/api/patients/{pid}/audit")
def audit(pid: str, who: dict = Depends(actor)):
    patient_for(pid, who, "view_audit")
    return db.list_audit(pid)


@app.post("/api/demo/reset")
def demo_reset(who: dict = Depends(actor)):
    if who["id"] != seed.CLINICIAN["id"]:
        raise HTTPException(403, "only the demo doctor can reset the demo patients")
    seed.seed(force=True)
    return {"ok": True}


@app.post("/api/demo/tick")
def demo_tick(who: dict = Depends(actor)):
    """Run the scheduler once now (for tests and demos)."""
    require_clinician(who)
    return {"created": scheduler.tick()}


class PushKeys(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class PushSub(BaseModel):
    endpoint: str = Field(max_length=1000)
    keys: PushKeys


@app.get("/api/push/key")
def push_key():
    """The public VAPID key the browser needs to subscribe, or null when notifications are not set up."""
    return {"key": push.public_key()}


@app.post("/api/patients/{pid}/push")
def push_subscribe(pid: str, body: PushSub, who: dict = Depends(actor)):
    if who["role"] != "patient":
        raise HTTPException(403, "only the patient can turn on notifications for their own phone")
    patient_for(pid, who, "push_subscribe")
    if not push.valid_endpoint(body.endpoint):
        raise HTTPException(400, "not a known push service")
    push.add(pid, body.model_dump())
    return {"ok": True}


@app.post("/api/patients/{pid}/push/test")
def push_test(pid: str, who: dict = Depends(actor)):
    if who["role"] != "patient":
        raise HTTPException(403, "patients only")
    return {"sent": push.notify(patient_for(pid, who, "push_test"), "call", tag="test")}


@app.post("/api/cron/tick")
def cron_tick(x_cron_secret: str | None = Header(default=None)):
    """Called every minute by Supabase pg_cron: fires the check-in and reminder calls that are due."""
    if not config.CRON_SECRET:
        raise HTTPException(503, "set RAFIK_CRON_SECRET to enable scheduled calls")
    if not hmac.compare_digest(x_cron_secret or "", config.CRON_SECRET):
        raise HTTPException(401, "bad cron secret")
    return {"created": [c["id"] for c in scheduler.tick()]}
