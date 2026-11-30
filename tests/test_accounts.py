"""Sign up / sign in, the doctor-patient link, and that a doctor only sees linked patients."""
from conftest import CLIN


def signup(client, **kw):
    body = {"email": "x@example.com", "password": "longpassword", "role": "patient", "name": "Test"} | kw
    return client.post("/api/auth/signup", json=body)


def tok(r):
    return {"X-Rafik-Token": r.json()["token"]}


def test_signup_signin_and_bad_password(client):
    r = signup(client, email="Pat@Example.com")
    assert r.status_code == 200 and r.json()["role"] == "patient"
    assert signup(client, email="pat@example.com").status_code == 400          # same email, any case
    ok = client.post("/api/auth/signin", json={"email": "pat@example.com", "password": "longpassword"})
    assert ok.status_code == 200 and ok.json()["token"] == r.json()["token"]
    assert client.post("/api/auth/signin", json={"email": "pat@example.com", "password": "wrongpassword"}).status_code == 401
    assert client.post("/api/auth/signin", json={"email": "nobody@example.com", "password": "longpassword"}).status_code == 401
    assert signup(client, email="short@example.com", password="123").status_code == 400
    assert client.get("/api/me", headers=tok(r)).json()["role"] == "patient"


def test_doctor_sees_patient_only_after_link_and_loses_access_on_unlink(client):
    doc = signup(client, email="doc@example.com", role="clinician", name="Dr. Test")
    pat = signup(client, email="p@example.com", name="Salah")
    pid, D, P = pat.json()["id"], tok(doc), tok(pat)
    assert client.get(f"/api/patients/{pid}", headers=D).status_code == 403
    code = client.get("/api/links", headers=D).json()["invite_code"]
    assert client.post("/api/links", json={"code": "WRONG1"}, headers=P).status_code == 400
    assert client.post("/api/links", json={"code": code.lower()}, headers=P).status_code == 200
    assert client.get(f"/api/patients/{pid}/summary?days=1", headers=D).status_code == 200
    assert [p["id"] for p in client.get("/api/patients", headers=D).json()] == [pid]
    assert client.get("/api/links", headers=P).json()["doctors"][0]["display_name"] == "Dr. Test"
    client.delete(f"/api/links/{doc.json()['id']}", headers=P)
    assert client.get(f"/api/patients/{pid}", headers=D).status_code == 403
    # the demo doctor never sees real patients
    assert client.get(f"/api/patients/{pid}", headers=CLIN).status_code == 403


def test_signup_with_code_links_at_once(client):
    doc = signup(client, email="doc2@example.com", role="clinician", name="Dr. Two")
    code = client.get("/api/links", headers=tok(doc)).json()["invite_code"]
    pat = signup(client, email="p2@example.com", invite_code=code)
    assert client.get(f"/api/patients/{pat.json()['id']}", headers=tok(doc)).status_code == 200


def test_new_patient_without_plan_can_talk_to_rafik(client):
    pat = signup(client, email="p3@example.com", name="Moncef")
    P, pid = tok(pat), pat.json()["id"]
    assert client.get(f"/api/patients/{pid}", headers=P).json()["today"] == []
    client.post(f"/api/patients/{pid}/consent", json={"accepted": True}, headers=P)
    c = client.post(f"/api/patients/{pid}/calls", json={"kind": "checkin"}, headers=P).json()
    first = client.post(f"/api/calls/{c['id']}/answer", headers=P).json()
    assert first["say"]
    # and the scheduler checks in on them without a plan
    from datetime import datetime
    from app import scheduler
    t = scheduler.checkin_times(pid, datetime.now().date().isoformat(), scheduler.DEFAULT_CHECKIN_WINDOWS)[0]
    now = datetime.combine(datetime.now().date(), datetime.strptime(t, "%H:%M").time())
    assert any(c["patient_id"] == pid for c in scheduler.tick(now))


def test_seed_accounts_and_demo_reset_keeps_them(client, monkeypatch):
    from app import db, seed
    monkeypatch.setenv("RAFIK_SEED_PATIENT_EMAIL", "old.man@example.com")
    monkeypatch.setenv("RAFIK_SEED_DOCTOR_EMAIL", "his.doctor@example.com")
    monkeypatch.setenv("RAFIK_SEED_PASSWORD", "demo-password-1")
    seed.seed_accounts()
    seed.seed_accounts()  # idempotent
    P = tok(client.post("/api/auth/signin", json={"email": "old.man@example.com", "password": "demo-password-1"}))
    D = tok(client.post("/api/auth/signin", json={"email": "his.doctor@example.com", "password": "demo-password-1"}))
    pid = client.get("/api/me", headers=P).json()["id"]
    assert client.get("/api/patients", headers=D).json()[0]["id"] == pid
    s = client.get(f"/api/patients/{pid}/summary?days=14", headers=D).json()
    assert s["data_note"]["events"] > 50
    calls = client.get(f"/api/patients/{pid}/calls", headers=D).json()
    assert len(calls) == 3 and all(c["transcript"] for c in calls)
    n = len(db.list_events(pid))
    assert client.post("/api/demo/reset", headers=D).status_code == 403   # only the demo doctor may reset
    assert client.post("/api/demo/reset", headers=CLIN).status_code == 200
    assert len(db.list_events(pid)) == n and db.get_user("old.man@example.com")


def test_cron_tick_needs_the_secret(client, monkeypatch):
    from app import config
    assert client.post("/api/cron/tick").status_code == 503
    monkeypatch.setattr(config, "CRON_SECRET", "s3cret")
    assert client.post("/api/cron/tick", headers={"X-Cron-Secret": "nope"}).status_code == 401
    assert client.post("/api/cron/tick", headers={"X-Cron-Secret": "s3cret"}).status_code == 200


def test_seed_accounts_finishes_after_an_interrupted_start(client, monkeypatch):
    from app import db, seed
    for k, v in (("RAFIK_SEED_PATIENT_EMAIL", "old.man@example.com"), ("RAFIK_SEED_DOCTOR_EMAIL", "his.doctor@example.com"),
                 ("RAFIK_SEED_PASSWORD", "demo-password-1")):
        monkeypatch.setenv(k, v)
    seed.seed_accounts()
    pid = db.get_user("old.man@example.com")["profile_id"]
    full = len(db.list_events(pid))
    # simulate a start that timed out half way: history partly written, not marked done
    db.conn().execute("DELETE FROM meta WHERE key LIKE 'accounts_seeded%'")
    db.conn().execute("DELETE FROM events WHERE patient_id=? AND kind='dose'", (pid,))
    db.conn().execute("DELETE FROM triggers WHERE key LIKE 'seeding|%'")
    db.conn().commit()
    seed.seed_accounts()
    seed.seed_accounts()  # a second instance starting at the same time does nothing
    assert len(db.list_events(pid)) == full and len(db.list_calls(pid)) == 3


def test_change_password(client):
    r = signup(client, email="pw@example.com")
    assert client.post("/api/auth/password", json={"old_password": "wrong-one", "new_password": "newpassword1"}, headers=tok(r)).status_code == 401
    assert client.post("/api/auth/password", json={"old_password": "longpassword", "new_password": "newpassword1"}, headers=tok(r)).status_code == 200
    assert client.post("/api/auth/signin", json={"email": "pw@example.com", "password": "newpassword1"}).status_code == 200
    assert client.post("/api/auth/signin", json={"email": "pw@example.com", "password": "longpassword"}).status_code == 401


def test_changing_the_seed_password_env_updates_both_accounts(client, monkeypatch):
    from app import seed
    for k, v in (("RAFIK_SEED_PATIENT_EMAIL", "a@example.com"), ("RAFIK_SEED_DOCTOR_EMAIL", "b@example.com"),
                 ("RAFIK_SEED_PASSWORD", "first-password")):
        monkeypatch.setenv(k, v)
    seed.seed_accounts()
    monkeypatch.setenv("RAFIK_SEED_PASSWORD", "second-password")
    seed.seed_accounts()
    for e in ("a@example.com", "b@example.com"):
        assert client.post("/api/auth/signin", json={"email": e, "password": "second-password"}).status_code == 200


def test_supabase_auth_path_and_migration(client, monkeypatch):
    from app import accounts, config, db
    sb = {}  # fake Supabase Auth: email -> [uid, password, confirmed]

    def fake(path, body, admin=False, method="POST"):
        if path == "signup":
            sb[body["email"]] = ["uid-" + body["email"], body["password"], body["email"] != "c@example.com"]
            u = {"id": sb[body["email"]][0]}
            return {"access_token": "x", "user": u} if sb[body["email"]][2] else u
        if path.startswith("token"):
            u = sb.get(body["email"])
            if not u or u[1] != body["password"]:
                raise accounts.AccountError("invalid_credentials")
            if not u[2]:
                raise accounts.AccountError("email_not_confirmed")
            return {"access_token": "x"}
        if path == "admin/users":
            sb[body["email"]] = ["uid-m", body["password"], True]
            return {"id": "uid-m"}
        sb[next(e for e, u in sb.items() if u[0] == path.split("/")[-1])][1] = body["password"]
        return {}

    old = signup(client, email="old@example.com")            # made before Supabase was switched on
    monkeypatch.setattr(config, "SUPABASE_URL", "https://sb.test")
    monkeypatch.setattr(accounts, "_sb", fake)
    assert client.post("/api/auth/signin", json={"email": "old@example.com", "password": "wrongpass1"}).status_code == 401
    assert client.post("/api/auth/signin", json={"email": "old@example.com", "password": "longpassword"}).json()["token"] == old.json()["token"]
    assert db.get_user("old@example.com")["password_hash"] == "supabase:uid-m" and "old@example.com" in sb
    assert client.post("/api/auth/password", json={"old_password": "longpassword", "new_password": "newpassword1"}, headers=tok(old)).status_code == 200
    assert client.post("/api/auth/signin", json={"email": "old@example.com", "password": "newpassword1"}).status_code == 200

    new = signup(client, email="n@example.com")
    assert new.json()["token"] and db.get_user("n@example.com")["password_hash"] == "supabase:uid-n@example.com"
    conf = signup(client, email="c@example.com")
    assert conf.json().get("confirm_email") and "token" not in conf.json()
    r = client.post("/api/auth/signin", json={"email": "c@example.com", "password": "longpassword"})
    assert r.status_code == 401 and "email" in r.json()["detail"]
