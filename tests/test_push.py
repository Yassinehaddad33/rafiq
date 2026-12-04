"""Web Push: subscribing, who may subscribe, encryption that a real browser can read, and when pushes go out."""
import base64
import json
from datetime import datetime

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app import db, push, scheduler
from conftest import AMIRA, CLIN, KARIM

b64e, b64d = push._b64e, push._b64d
ENDPOINT = "https://web.push.apple.com/QGuQyavXutnMH"


def _browser():
    """A fake browser subscription whose private key we keep, so a test can decrypt like the phone does."""
    k = ec.generate_private_key(ec.SECP256R1())
    pub = k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    auth = b"0123456789abcdef"
    return k, {"endpoint": ENDPOINT, "keys": {"p256dh": b64e(pub), "auth": b64e(auth)}}


def _decrypt(k, sub, blob):
    salt, idlen = blob[:16], blob[20]
    as_pub, ct = blob[21:21 + idlen], blob[21 + idlen:]
    ua_pub = b64d(sub["keys"]["p256dh"])
    shared = k.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_pub))
    ikm = HKDF(hashes.SHA256(), 32, b64d(sub["keys"]["auth"]), b"WebPush: info\x00" + ua_pub + as_pub).derive(shared)
    cek = HKDF(hashes.SHA256(), 16, salt, b"Content-Encoding: aes128gcm\x00").derive(ikm)
    nonce = HKDF(hashes.SHA256(), 12, salt, b"Content-Encoding: nonce\x00").derive(ikm)
    out = AESGCM(cek).decrypt(nonce, ct, None)
    assert out.endswith(b"\x02")
    return json.loads(out[:-1])


@pytest.fixture()
def vapid(monkeypatch):
    key = b64e(ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value.to_bytes(32, "big"))
    monkeypatch.setenv("RAFIK_VAPID_PRIVATE_KEY", key)
    sent = []

    class R:
        status_code = 201

    def post(url, content, headers, timeout):
        sent.append((url, content, headers))
        return R()
    monkeypatch.setattr(push.httpx, "post", post)
    return sent


def test_key_is_null_until_configured(client, monkeypatch):
    monkeypatch.delenv("RAFIK_VAPID_PRIVATE_KEY", raising=False)
    assert client.get("/api/push/key").json() == {"key": None}
    assert push.notify(db.get_patient("pat_amira"), "call") == 0


def test_only_the_patient_subscribes_and_only_to_a_real_push_service(client, vapid):
    _, sub = _browser()
    assert client.post("/api/patients/pat_amira/push", json=sub, headers=KARIM).status_code == 403
    assert client.post("/api/patients/pat_amira/push", json=sub, headers=CLIN).status_code == 403
    for bad in ("http://web.push.apple.com/x", "https://localhost/x", "https://evil.example/push.apple.com"):
        assert client.post("/api/patients/pat_amira/push", json={**sub, "endpoint": bad}, headers=AMIRA).status_code == 400
    assert client.post("/api/patients/pat_amira/push", json=sub, headers=AMIRA).status_code == 200
    assert client.post("/api/patients/pat_amira/push", json=sub, headers=AMIRA).status_code == 200   # same phone again
    assert [s["endpoint"] for s in push.subs("pat_amira")] == [ENDPOINT]
    assert push.subs("pat_karim") == []


def test_push_is_readable_by_the_phone_and_signed(client, vapid):
    k, sub = _browser()
    client.post("/api/patients/pat_amira/push", json=sub, headers=AMIRA)
    assert client.post("/api/patients/pat_amira/push/test", headers=AMIRA).json() == {"sent": 1}
    url, blob, headers = vapid[0]
    assert url == ENDPOINT and headers["Content-Encoding"] == "aes128gcm"
    msg = _decrypt(k, sub, blob)
    assert msg["title"] == "Rafik is calling you" and msg["url"] == "/patient"
    # VAPID JWT verifies with the public key the browser was given
    t = headers["Authorization"].split("t=")[1].split(",")[0]
    head, sig = t.rsplit(".", 1)
    claims = json.loads(b64d(head.split(".")[1]))
    assert claims["aud"] == "https://web.push.apple.com"
    pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b64d(client.get("/api/push/key").json()["key"]))
    raw = b64d(sig)
    pub.verify(encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")), head.encode(), ec.ECDSA(hashes.SHA256()))


def test_web_call_pushes_and_gone_phone_is_forgotten(client, vapid, monkeypatch):
    k, sub = _browser()
    client.post("/api/patients/pat_amira/push", json=sub, headers=AMIRA)
    client.post("/api/patients/pat_amira/calls", json={"kind": "checkin"}, headers=AMIRA)
    assert len(vapid) == 1 and _decrypt(k, sub, vapid[0][1])["title"] == "Rafik is calling you"

    class Gone:
        status_code = 410
    monkeypatch.setattr(push.httpx, "post", lambda *a, **kw: Gone())
    client.post("/api/patients/pat_amira/calls", json={"kind": "checkin"}, headers=AMIRA)
    assert push.subs("pat_amira") == []


def test_appointment_reminders_evening_before_and_two_hours_before():
    p = {"plan": {"appointments": [{"date": "2026-12-05", "time": "10:30"}, {"date": "bad", "time": "x"}]}}
    assert [w for w, _ in scheduler.due_appointments(p, datetime(2026, 12, 4, 18, 0))] == ["appt_tomorrow"]
    assert [w for w, _ in scheduler.due_appointments(p, datetime(2026, 12, 5, 8, 30))] == ["appt_soon"]
    assert scheduler.due_appointments(p, datetime(2026, 12, 5, 9, 0)) == []


def test_subscriptions_read_from_postgres_style_rows(monkeypatch):
    class Cur:
        def fetchone(self):
            return {"value": json.dumps([{"endpoint": ENDPOINT}])}   # psycopg dict_row, as on Vercel + Supabase

    class Conn:
        def execute(self, *a):
            return Cur()
    monkeypatch.setattr(db, "conn", lambda: Conn())
    assert push.subs("pat_amira") == [{"endpoint": ENDPOINT}]


def test_call_push_opens_that_call(client, vapid):
    k, sub = _browser()
    client.post("/api/patients/pat_amira/push", json=sub, headers=AMIRA)
    c = client.post("/api/patients/pat_amira/calls", json={"kind": "checkin"}, headers=AMIRA).json()
    assert _decrypt(k, sub, vapid[-1][1])["url"] == f"/patient?call={c['id']}"


def test_stale_ringing_call_never_rings_instead_of_the_new_one(client):
    old = client.post("/api/patients/pat_amira/calls", json={"kind": "pill", "slot": "08:00"}, headers=AMIRA).json()
    db.conn().execute("UPDATE calls SET created_at=? WHERE id=?", ("2020-01-01T00:00:00+00:00", old["id"]))
    db.conn().commit()
    new = client.post("/api/patients/pat_amira/calls", json={"kind": "checkin"}, headers=AMIRA).json()
    r = client.get("/api/patients/pat_amira/calls?ringing=true", headers=AMIRA).json()
    assert [c["id"] for c in r] == [new["id"]]
    assert client.get(f"/api/calls/{old['id']}", headers=AMIRA).json()["status"] == "missed"


def test_phone_call_audio_is_remade_on_any_server_instance(client, monkeypatch):
    from app import main, voice
    monkeypatch.setattr(voice, "synth", lambda text, lang, companion="male": ("k1", b"mp3:" + text.encode()))
    url = main.voice_url("k1", "Hello.", "en", "male").split("/voice/", 1)[1]
    assert client.get("/voice/" + url).content == b"mp3:Hello."
    assert client.get("/voice/" + url.replace("s=", "s=0")).status_code == 404       # bad signature
    assert client.get("/voice/" + url.replace("k1.mp3", "k2.mp3")).status_code == 404   # text of another key
