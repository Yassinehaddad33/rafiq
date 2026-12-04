"""Real phone calls through Twilio Programmable Voice (F11).

RAFIK's words are spoken with <Say>; the patient's answer is transcribed by
Twilio's built-in speech recognition (<Gather input="speech">) and fed to the
same call engine as the web call screen.
"""
from __future__ import annotations

import logging
import os

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from . import config, conversation, db
from . import voice as tts_voice

log = logging.getLogger("rafik.telephony")
router = APIRouter(prefix="/twilio", tags=["twilio"])

VOICES = {"en": os.environ.get("TWILIO_VOICE_EN", "Polly.Joanna"), "fr": os.environ.get("TWILIO_VOICE_FR", "Polly.Lea")}
SPEECH_LANG = {"en": "en-US", "fr": "fr-FR", "ar": "ar-TN"}


def place_call(call: dict, phone: str) -> str | None:
    if not config.TWILIO_ENABLED:
        return None
    from twilio.rest import Client
    client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
    base = config.PUBLIC_BASE_URL
    tw = client.calls.create(
        to=phone, from_=config.TWILIO_FROM_NUMBER,
        url=f"{base}/twilio/voice/{call['id']}", method="POST",
        status_callback=f"{base}/twilio/status/{call['id']}", status_callback_method="POST",
        status_callback_event=["completed"], timeout=30,
    )
    log.info("placed Twilio call %s for %s", tw.sid, call["id"])
    return tw.sid


async def _verify(request: Request) -> dict:
    form = dict(await request.form())
    if config.TWILIO_AUTH_TOKEN and config.PUBLIC_BASE_URL:
        from twilio.request_validator import RequestValidator
        url = config.PUBLIC_BASE_URL + request.url.path
        sig = request.headers.get("X-Twilio-Signature", "")
        if not RequestValidator(config.TWILIO_AUTH_TOKEN).validate(url, form, sig):
            raise HTTPException(403, "invalid Twilio signature")
    return form


def _speak(target, s: str, lang: str, companion: str = "male"):
    """Rafik's (or Rafika's) ElevenLabs voice when available, otherwise Twilio's own voice."""
    out = tts_voice.synth(s, lang, companion=companion) if config.PUBLIC_BASE_URL else None
    if out:
        from .main import voice_url   # late import: main imports this module
        target.play(voice_url(out[0], s, lang, companion))
    else:
        target.say(tts_voice.spoken(s, lang), voice=VOICES.get(lang), language=SPEECH_LANG.get(lang))


def _twiml(call: dict, sentences: list[str], ended: bool) -> Response:
    from twilio.twiml.voice_response import Gather, VoiceResponse
    lang = call["context"]["lang"]
    who = (call.get("state") or {}).get("companion") or call["context"].get("companion")
    who = "female" if who == "female" else "male"   # the voice table knows only these two
    vr = VoiceResponse()
    if ended:
        for s in sentences:
            _speak(vr, s, lang, who)
        vr.hangup()
    else:
        g = Gather(input="speech", action=f"/twilio/gather/{call['id']}", method="POST",
                   language=SPEECH_LANG.get(lang), speech_timeout="auto", timeout=6)
        for s in sentences:
            _speak(g, s, lang, who)
        vr.append(g)
        # no speech heard: re-prompt once through the gather endpoint with empty text
        vr.redirect(f"/twilio/gather/{call['id']}?silence=1", method="POST")
    return Response(str(vr), media_type="application/xml")


@router.post("/voice/{call_id}")
async def voice(call_id: str, request: Request):
    await _verify(request)
    call = db.get_call(call_id)
    if not call:
        raise HTTPException(404)
    say = conversation.start(call)
    return _twiml(call, say, ended=False)


@router.post("/gather/{call_id}")
async def gather(call_id: str, request: Request):
    form = await _verify(request)
    call = db.get_call(call_id)
    if not call:
        raise HTTPException(404)
    text = form.get("SpeechResult", "")
    if not text and request.query_params.get("silence"):
        call["state"]["silences"] = call["state"].get("silences", 0) + 1
        db.save_call(call)
        if call["state"]["silences"] >= 2:
            conversation.end_call(call, reason="no_speech")
            return _twiml(call, [conversation.t(call["context"]["lang"], "bye",
                                                name=db.get_patient(call["patient_id"])["display_name"].split()[0])], True)
        last = next((x["text"] for x in reversed(call["transcript"]) if x["who"] == "rafik"), "")
        return _twiml(call, [last], ended=False)
    res = conversation.respond(call, text)
    return _twiml(call, res["say"], ended=res["ended"])


@router.post("/status/{call_id}")
async def status(call_id: str, request: Request):
    form = await _verify(request)
    call = db.get_call(call_id)
    if not call:
        raise HTTPException(404)
    st = form.get("CallStatus")
    if st in ("no-answer", "busy", "failed", "canceled") and call["status"] == "ringing":
        conversation.mark_missed(call)
    elif call["status"] == "active":
        conversation.end_call(call, reason=st or "completed")
    return Response("", status_code=204)
