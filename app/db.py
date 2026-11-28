"""SQLite storage. JSON columns keep the schema small for a hackathon build."""
import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import config

_local = threading.local()

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    age INTEGER,
    city TEXT,
    phone TEXT,
    language TEXT DEFAULT 'en',
    token TEXT NOT NULL,
    plan_json TEXT,
    plan_status TEXT DEFAULT 'none',      -- none | unconfirmed | confirmed
    plan_entered_by TEXT,
    confirmed_by TEXT,
    confirmed_at TEXT,
    consent_at TEXT,
    fictional INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS clinicians (
    id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    token TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS calls (
    id TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    kind TEXT NOT NULL,                    -- pill | checkin | lunch
    channel TEXT NOT NULL,                 -- web | phone
    status TEXT NOT NULL,                  -- ringing | active | ended | missed
    created_at TEXT NOT NULL,
    started_at TEXT,
    ended_at TEXT,
    context_json TEXT,
    state_json TEXT,
    transcript_json TEXT DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    ts TEXT NOT NULL,
    kind TEXT NOT NULL,                    -- dose | symptom | glucose | meal | flag | injection | note | call
    data_json TEXT NOT NULL,
    rule_ids TEXT DEFAULT '[]',
    source TEXT,                           -- call:<id> | app | seed
    simulated INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_events_patient_ts ON events(patient_id, ts);
CREATE TABLE IF NOT EXISTS triggers (
    key TEXT PRIMARY KEY,                  -- patient|date|slot, prevents double calls
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    patient_id TEXT
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def conn() -> sqlite3.Connection:
    c = getattr(_local, "conn", None)
    path = config.DB_PATH
    if c is None or getattr(_local, "path", None) != path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(path, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.executescript(SCHEMA)
        _local.conn, _local.path = c, path
    return c


def reset_connection() -> None:
    c = getattr(_local, "conn", None)
    if c is not None:
        c.close()
    _local.conn = None


def row_to_dict(row) -> dict | None:
    if row is None:
        return None
    d = dict(row)
    for k in list(d):
        if k.endswith("_json") and d[k] is not None:
            d[k[:-5]] = json.loads(d.pop(k))
        elif k == "rule_ids" and d[k] is not None:
            d[k] = json.loads(d[k])
    return d


# ---------- patients ----------
def get_patient(pid: str) -> dict | None:
    return row_to_dict(conn().execute("SELECT * FROM patients WHERE id=?", (pid,)).fetchone())


def list_patients() -> list[dict]:
    return [row_to_dict(r) for r in conn().execute("SELECT * FROM patients ORDER BY display_name")]


def upsert_patient(p: dict) -> None:
    c = conn()
    cols = ["id", "display_name", "age", "city", "phone", "language", "token", "plan_json", "plan_status",
            "plan_entered_by", "confirmed_by", "confirmed_at", "consent_at", "fictional"]
    vals = [p.get("id"), p.get("display_name"), p.get("age"), p.get("city"), p.get("phone"), p.get("language", "en"),
            p.get("token"), json.dumps(p["plan"]) if p.get("plan") is not None else None, p.get("plan_status", "none"),
            p.get("plan_entered_by"), p.get("confirmed_by"), p.get("confirmed_at"), p.get("consent_at"),
            int(p.get("fictional", 1))]
    c.execute(f"INSERT OR REPLACE INTO patients ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", vals)
    c.commit()


def update_patient(pid: str, **fields) -> None:
    if "plan" in fields:
        fields["plan_json"] = json.dumps(fields.pop("plan"))
    sets = ", ".join(f"{k}=?" for k in fields)
    conn().execute(f"UPDATE patients SET {sets} WHERE id=?", [*fields.values(), pid])
    conn().commit()


# ---------- clinicians ----------
def upsert_clinician(cid: str, name: str, token: str) -> None:
    conn().execute("INSERT OR REPLACE INTO clinicians (id, display_name, token) VALUES (?,?,?)", (cid, name, token))
    conn().commit()


def clinician_by_token(token: str) -> dict | None:
    return row_to_dict(conn().execute("SELECT * FROM clinicians WHERE token=?", (token,)).fetchone())


def patient_by_token(token: str) -> dict | None:
    return row_to_dict(conn().execute("SELECT * FROM patients WHERE token=?", (token,)).fetchone())


# ---------- calls ----------
def create_call(patient_id: str, kind: str, channel: str, context: dict) -> dict:
    cid = new_id("call")
    conn().execute(
        "INSERT INTO calls (id, patient_id, kind, channel, status, created_at, context_json, state_json) VALUES (?,?,?,?,?,?,?,?)",
        (cid, patient_id, kind, channel, "ringing", now_iso(), json.dumps(context), json.dumps({})),
    )
    conn().commit()
    return get_call(cid)


def get_call(cid: str) -> dict | None:
    return row_to_dict(conn().execute("SELECT * FROM calls WHERE id=?", (cid,)).fetchone())


def restore_call(call: dict) -> None:
    """Re-create a call this server has never seen (serverless hosts run several servers)."""
    conn().execute(
        "INSERT OR REPLACE INTO calls (id, patient_id, kind, channel, status, created_at, started_at, ended_at, "
        "context_json, state_json, transcript_json) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (call["id"], call["patient_id"], call["kind"], call["channel"], call["status"], call["created_at"],
         call.get("started_at"), call.get("ended_at"), json.dumps(call.get("context") or {}),
         json.dumps(call.get("state") or {}), json.dumps(call.get("transcript") or [])),
    )
    conn().commit()


def save_call(call: dict) -> None:
    conn().execute(
        "UPDATE calls SET status=?, started_at=?, ended_at=?, state_json=?, transcript_json=? WHERE id=?",
        (call["status"], call.get("started_at"), call.get("ended_at"), json.dumps(call.get("state", {})),
         json.dumps(call.get("transcript", [])), call["id"]),
    )
    conn().commit()


def ringing_calls(patient_id: str) -> list[dict]:
    rows = conn().execute(
        "SELECT * FROM calls WHERE patient_id=? AND status='ringing' AND channel='web' ORDER BY created_at", (patient_id,))
    return [row_to_dict(r) for r in rows]


def list_calls(patient_id: str, limit: int = 50) -> list[dict]:
    rows = conn().execute("SELECT * FROM calls WHERE patient_id=? ORDER BY created_at DESC LIMIT ?", (patient_id, limit))
    return [row_to_dict(r) for r in rows]


def all_ringing_calls() -> list[dict]:
    return [row_to_dict(r) for r in conn().execute("SELECT * FROM calls WHERE status='ringing'")]


# ---------- events ----------
def add_event(patient_id: str, kind: str, data: dict, rule_ids=None, source: str = "app",
              ts: str | None = None, simulated: bool = False) -> dict:
    eid = new_id("evt")
    conn().execute(
        "INSERT INTO events (id, patient_id, ts, kind, data_json, rule_ids, source, simulated) VALUES (?,?,?,?,?,?,?,?)",
        (eid, patient_id, ts or now_iso(), kind, json.dumps(data), json.dumps(rule_ids or []), source, int(simulated)),
    )
    conn().commit()
    return {"id": eid, "patient_id": patient_id, "kind": kind, "data": data, "rule_ids": rule_ids or [], "ts": ts}


def list_events(patient_id: str, since_iso: str | None = None, kind: str | None = None) -> list[dict]:
    q, args = "SELECT * FROM events WHERE patient_id=?", [patient_id]
    if since_iso:
        q += " AND ts>=?"
        args.append(since_iso)
    if kind:
        q += " AND kind=?"
        args.append(kind)
    q += " ORDER BY ts"
    return [row_to_dict(r) for r in conn().execute(q, args)]


def last_event(patient_id: str, kind: str, pred=None) -> dict | None:
    rows = conn().execute("SELECT * FROM events WHERE patient_id=? AND kind=? ORDER BY ts DESC LIMIT 50", (patient_id, kind))
    for r in rows:
        d = row_to_dict(r)
        if pred is None or pred(d):
            return d
    return None


# ---------- scheduler triggers ----------
def claim_trigger(key: str) -> bool:
    try:
        conn().execute("INSERT INTO triggers (key, created_at) VALUES (?,?)", (key, now_iso()))
        conn().commit()
        return True
    except sqlite3.IntegrityError:
        return False


# ---------- audit ----------
def audit(actor: str, action: str, patient_id: str | None = None) -> None:
    conn().execute("INSERT INTO audit (ts, actor, action, patient_id) VALUES (?,?,?,?)", (now_iso(), actor, action, patient_id))
    conn().commit()


def list_audit(patient_id: str, limit: int = 100) -> list[dict]:
    rows = conn().execute("SELECT * FROM audit WHERE patient_id=? ORDER BY id DESC LIMIT ?", (patient_id, limit))
    return [dict(r) for r in rows]


def get_event(eid: str) -> dict | None:
    return row_to_dict(conn().execute("SELECT * FROM events WHERE id=?", (eid,)).fetchone())


def delete_event(eid: str) -> None:
    conn().execute("DELETE FROM events WHERE id=?", (eid,))
    conn().commit()


def update_event(eid: str, data: dict, rule_ids=None) -> None:
    if rule_ids is None:
        conn().execute("UPDATE events SET data_json=? WHERE id=?", (json.dumps(data), eid))
    else:
        conn().execute("UPDATE events SET data_json=?, rule_ids=? WHERE id=?", (json.dumps(data), json.dumps(rule_ids), eid))
    conn().commit()
