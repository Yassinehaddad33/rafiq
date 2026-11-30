"""Gemini as the model when only a Gemini key is set: same prompts, same filters, same fallbacks."""
import json
from types import SimpleNamespace

import httpx

from app import config, conversation, llm


def gemini(monkeypatch, replies, status=200):
    sent = []

    def post(url, json=None, headers=None, timeout=None):
        sent.append({"url": url, "body": json, "headers": headers})
        if callable(status):
            code = status(url)
        else:
            code = status
        if code != 200:
            return SimpleNamespace(status_code=code, text="nope", json=lambda: {})
        text = replies.pop(0)
        return SimpleNamespace(status_code=200, text="", json=lambda: {
            "candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}]})
    monkeypatch.setattr(config, "RAFIK_OFFLINE", False)
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr(llm, "_gemini_model", None)
    monkeypatch.setattr(httpx, "post", post)
    return sent


def test_gemini_chat_gets_system_prompt_and_history(monkeypatch):
    sent = gemini(monkeypatch, ["Oh, a full house! That sounds lovely."])
    out = llm.chat("You are RAFIK.", [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "Hello!"},
                                     {"role": "user", "content": "my grandchildren are here"}])
    assert out == "Oh, a full house! That sounds lovely."
    body = sent[0]["body"]
    assert body["system_instruction"]["parts"][0]["text"] == "You are RAFIK."
    assert [c["role"] for c in body["contents"]] == ["user", "model", "user"]
    assert sent[0]["headers"]["x-goog-api-key"] == "test-gemini-key" and "key=" not in sent[0]["url"]


def test_gemini_structured_returns_json(monkeypatch):
    gemini(monkeypatch, [json.dumps({"fatigue": 8, "pain": None, "mood": 4, "sleep": None, "summary": "tired",
                                     "question_for_doctor": None})])
    out = conversation.extract_checkin("I'm exhausted and a bit down")
    assert out["fatigue"] == 8 and out["extracted_by"].startswith("gemini")


def test_gemini_reassurance_is_still_filtered(monkeypatch):
    gemini(monkeypatch, ["Don't worry, it's probably nothing."])
    call = {"context": {"lang": "en"}, "transcript": [], "state": {}}
    out = conversation.warm_ack(call, {"display_name": "Amira"}, "I felt odd today")
    assert "worry" not in out.lower() and out


def test_gemini_failure_falls_back(monkeypatch):
    gemini(monkeypatch, [], status=500)
    assert conversation.extract_checkin("fine")["extracted_by"] == "offline-rules"


def test_gemini_tries_another_model_when_one_is_retired(monkeypatch):
    sent = gemini(monkeypatch, ["Hello there."], status=lambda url: 404 if config.GEMINI_MODEL in url else 200)
    assert llm.chat("sys", [{"role": "user", "content": "hi"}]) == "Hello there."
    assert len(sent) == 2 and llm._gemini_model != config.GEMINI_MODEL


def test_gemini_busy_tries_another_model(monkeypatch):
    sent = gemini(monkeypatch, ["Hi Amira."], status=lambda url: 503 if config.GEMINI_MODEL in url else 200)
    assert llm.chat("sys", [{"role": "user", "content": "hi"}]) == "Hi Amira."
    assert len(sent) == 2
