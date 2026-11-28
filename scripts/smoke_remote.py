"""Check a deployed RAFIK end to end:  python scripts/smoke_remote.py https://your-app.vercel.app
Runs the phone flows several times (serverless hosts may answer each request from a
different server) and prints PASS/FAIL per step. Never prints keys."""
import sys
import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
A = {"X-Rafik-Token": "demo-amira"}
ok_all = True


def check(name, cond, extra=""):
    global ok_all
    ok_all &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra else ""))


with httpx.Client(base_url=BASE, timeout=60, follow_redirects=True) as c:
    s = c.get("/api/status").json()
    check("status", True, f"voice={s.get('voice')} claude={s.get('claude')[:20]}")
    for page in ("/", "/patient?token=demo-amira", "/clinician?token=demo-clinician", "/static/icons/apple-touch-icon.png", "/static/manifest.webmanifest"):
        r = c.get(page); check(f"page {page}", r.status_code == 200, str(r.status_code))
    c.post("/api/patients/pat_amira/consent", json={"accepted": True}, headers=A)
    for run in range(3):
        call = c.post("/api/patients/pat_amira/calls", json={"kind": "checkin", "channel": "web"}, headers=A).json()
        h = {**A, "X-Rafik-Call": call.get("snapshot", "")}
        r = c.post(f"/api/calls/{call['id']}/answer", headers=h)
        good = r.status_code == 200
        steps = []
        for text in ["I'm a bit tired", "6", "7", "5", "I cooked lunch", "no that's all"]:
            if not good:
                break
            h["X-Rafik-Call"] = r.json().get("snapshot", h["X-Rafik-Call"])
            r = c.post(f"/api/calls/{call['id']}/say", json={"text": text}, headers=h)
            good = r.status_code == 200
            steps.append(r.json().get("step") if good else r.status_code)
        check(f"check-in call #{run + 1}", good, str(steps))
    pill = c.post("/api/patients/pat_amira/calls", json={"kind": "pill", "channel": "web", "slot": "21:00"}, headers=A).json()
    h = {**A, "X-Rafik-Call": pill["snapshot"]}
    r = c.post(f"/api/calls/{pill['id']}/answer", headers=h); h["X-Rafik-Call"] = r.json()["snapshot"]
    r = c.post(f"/api/calls/{pill['id']}/say", json={"text": "yes"}, headers=h)
    check("medicine call: yes", r.status_code == 200, r.json().get("step") if r.status_code == 200 else r.text[:80])
    r = c.post("/api/tts", json={"text": "Hello Amira, it's Rafik.", "lang": "en"}, headers=A)
    check("Rafik's voice (ElevenLabs)", r.status_code == 200 and r.headers.get("content-type") == "audio/mpeg", f"{r.status_code} {len(r.content)} bytes")
    if r.status_code == 200:
        # round trip: Rafik's own voice, transcribed back by the hands-free listening
        st = c.post("/api/stt", files={"audio": ("turn.mp3", r.content, "audio/mpeg")}, data={"lang": "en"}, headers=A)
        heard = st.json().get("text", "") if st.status_code == 200 else st.text[:80]
        check("hands-free listening (speech to text)", st.status_code == 200 and "amira" in heard.lower(), f"{st.status_code} heard: {heard!r}")
    m = c.post("/api/patients/pat_amira/meals", data={"demo": "1"}, headers=A)
    check("meal scan", m.status_code == 200, str(m.status_code))
    if m.status_code == 200:
        r = c.put(f"/api/patients/pat_amira/meals/{m.json()['event_id']}", json={"items": [{"food_id": "salad_fresh", "grams": 150}]}, headers=A)
        check("meal correction", r.status_code == 200, str(r.status_code))
    r = c.post("/api/patients/pat_amira/lab-report", data={"demo": "1"}, headers=A)
    check("lab report", r.status_code == 200, str(r.status_code))
    r = c.post("/api/patients/pat_amira/glucose", json={"text": "126 mg/dL"}, headers=A)
    check("glucose", r.status_code == 200, str(r.status_code))
    r = c.post("/api/patients/pat_amira/notes", json={"kind": "question_for_doctor", "text": "Why is my HbA1c high?"}, headers=A)
    check("question for doctor", r.status_code == 200, str(r.status_code))
print("\nALL PASS" if ok_all else "\nSOME CHECKS FAILED")
sys.exit(0 if ok_all else 1)
