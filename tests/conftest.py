import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["RAFIK_OFFLINE"] = "1"          # tests never call external APIs
os.environ["GEMINI_API_KEY"] = ""          # a real key in .env must not change which model path tests use
os.environ["GOOGLE_API_KEY"] = ""
os.environ["RAFIK_SCHEDULER"] = "0"
os.environ.pop("TWILIO_ACCOUNT_SID", None)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from app import config, db, seed
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setattr(config, "RAFIK_OFFLINE", True)
    # one fake voice per companion and language, whatever .env holds (tests that need a missing voice remove one)
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", {"male": {"ar": "voice-ar", "en": "voice-en", "fr": "voice-fr"},
                                                      "female": {"ar": "voice-ar-f", "en": "voice-en-f", "fr": "voice-fr-f"}})
    db.reset_connection()
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        seed.seed(force=True)
        # The demo people speak Derja; most tests check the English wording, Derja has its own tests.
        for pid in ("pat_amira", "pat_karim"):
            db.update_patient(pid, language="en")
        yield c
    db.reset_connection()


AMIRA = {"X-Rafik-Token": "demo-amira"}
KARIM = {"X-Rafik-Token": "demo-karim"}
CLIN = {"X-Rafik-Token": "demo-clinician"}


def call(client, pid, headers, kind, **kw):
    c = client.post(f"/api/patients/{pid}/calls", json={"kind": kind, **kw}, headers=headers).json()
    first = client.post(f"/api/calls/{c['id']}/answer", headers=headers).json()
    return c["id"], first


def say(client, cid, headers, text):
    return client.post(f"/api/calls/{cid}/say", json={"text": text}, headers=headers).json()
