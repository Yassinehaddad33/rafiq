"""Web Push (RFC 8030/8291/8292) to the phone the patient turned notifications on for.

iPhone: works only when Rafik is added to the Home Screen (iOS 16.4+) and the person tapped "Turn on".
Needs RAFIK_VAPID_PRIVATE_KEY (make one with `python -m app.push`). Without it, push is simply off.
Notification text is kept generic (no medicine names): it shows on the lock screen.
"""
from __future__ import annotations

import base64
import json
import logging
import os
import struct
import time
from urllib.parse import urlparse

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from . import config, db

log = logging.getLogger("rafik.push")
MAX_SUBS = 5
# Only real push services: the server POSTs to this URL, so a made-up endpoint must not reach anything else.
PUSH_HOSTS = (".push.apple.com", "fcm.googleapis.com", ".push.services.mozilla.com", ".notify.windows.com")

TEXT = {
    "call": {"en": ("Rafik is calling you", "Tap to answer"),
             "fr": ("Rafik vous appelle", "Touchez pour répondre"),
             "ar": ("رفيق يعيّطلك", "اضغط باش تجاوب")},
    "appt_tomorrow": {"en": ("Appointment tomorrow", "Tomorrow at {time}"),
                      "fr": ("Rendez-vous demain", "Demain à {time}"),
                      "ar": ("عندك موعد غدوة", "غدوة على {time}")},
    "appt_soon": {"en": ("Appointment soon", "Today at {time}"),
                  "fr": ("Rendez-vous bientôt", "Aujourd'hui à {time}"),
                  "ar": ("عندك موعد اليوم", "اليوم على {time}")},
}


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _key():
    raw = os.environ.get("RAFIK_VAPID_PRIVATE_KEY", "").strip()
    if not raw:
        return None
    return ec.derive_private_key(int.from_bytes(_b64d(raw), "big"), ec.SECP256R1())


def _pub(k) -> bytes:
    return k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def public_key() -> str | None:
    k = _key()
    return _b64e(_pub(k)) if k else None


def valid_endpoint(url: str) -> bool:
    u = urlparse(url or "")
    host = u.hostname or ""
    return u.scheme == "https" and any(host == h.lstrip(".") or host.endswith(h) for h in PUSH_HOSTS)


# ---------- subscriptions (kept in the meta table: no schema change) ----------
def subs(pid: str) -> list[dict]:
    row = db.conn().execute("SELECT value FROM meta WHERE key=?", (f"push:{pid}",)).fetchone()
    return json.loads(row["value"]) if row and row["value"] else []   # by name: Postgres rows are dicts


def _save(pid: str, items: list[dict]) -> None:
    db._upsert("meta", {"key": f"push:{pid}", "value": json.dumps(items)}, key="key")


def add(pid: str, sub: dict) -> None:
    items = [s for s in subs(pid) if s["endpoint"] != sub["endpoint"]]
    _save(pid, (items + [sub])[-MAX_SUBS:])


def remove(pid: str, endpoint: str) -> None:
    _save(pid, [s for s in subs(pid) if s["endpoint"] != endpoint])


# ---------- sending ----------
def _encrypt(payload: bytes, p256dh: str, auth: str) -> bytes:
    """aes128gcm content encoding (RFC 8291)."""
    ua_pub = _b64d(p256dh)
    eph = ec.generate_private_key(ec.SECP256R1())
    as_pub = _pub(eph)
    shared = eph.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua_pub))
    ikm = HKDF(hashes.SHA256(), 32, _b64d(auth), b"WebPush: info\x00" + ua_pub + as_pub).derive(shared)
    salt = os.urandom(16)
    cek = HKDF(hashes.SHA256(), 16, salt, b"Content-Encoding: aes128gcm\x00").derive(ikm)
    nonce = HKDF(hashes.SHA256(), 12, salt, b"Content-Encoding: nonce\x00").derive(ikm)
    body = AESGCM(cek).encrypt(nonce, payload + b"\x02", None)
    return salt + struct.pack(">IB", 4096, len(as_pub)) + as_pub + body


def _vapid(endpoint: str, k) -> str:
    u = urlparse(endpoint)
    sub = os.environ.get("RAFIK_VAPID_SUBJECT") or (config.PUBLIC_BASE_URL or "mailto:rafik@example.com")
    seg = lambda d: _b64e(json.dumps(d, separators=(",", ":")).encode())  # noqa: E731
    head = seg({"typ": "JWT", "alg": "ES256"}) + "." + seg({"aud": f"{u.scheme}://{u.netloc}", "exp": int(time.time()) + 12 * 3600, "sub": sub})
    r, s = decode_dss_signature(k.sign(head.encode(), ec.ECDSA(hashes.SHA256())))
    return f"vapid t={head}.{_b64e(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}, k={_b64e(_pub(k))}"


def notify(patient: dict, what: str, url: str = "/patient", tag: str = "rafik", ttl: int = 180, **fmt) -> int:
    """Send to every phone of this patient. Never raises: a failed push must not stop a call. Returns how many went out."""
    k = _key()
    if not k:
        return 0
    lang = patient.get("language") if patient.get("language") in ("en", "fr", "ar") else "en"
    title, body = TEXT[what][lang]
    payload = json.dumps({"title": title, "body": body.format(**fmt), "url": url, "tag": tag}).encode()
    sent = 0
    for s in subs(patient["id"]):
        try:
            r = httpx.post(s["endpoint"], content=_encrypt(payload, s["keys"]["p256dh"], s["keys"]["auth"]), timeout=5, headers={
                "Authorization": _vapid(s["endpoint"], k), "TTL": str(ttl), "Urgency": "high",
                "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream"})
            if r.status_code in (404, 410):   # the phone unsubscribed or the app was removed
                remove(patient["id"], s["endpoint"])
            elif r.status_code < 300:
                sent += 1
            else:
                log.warning("push refused: %s %s", r.status_code, r.text[:200])
        except Exception as e:  # noqa: BLE001
            log.warning("push failed: %s", type(e).__name__)
    return sent


if __name__ == "__main__":  # print a new private key for RAFIK_VAPID_PRIVATE_KEY
    print(_b64e(ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value.to_bytes(32, "big")))
