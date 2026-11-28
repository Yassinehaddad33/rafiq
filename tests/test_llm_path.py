"""Online path with a fake Claude client: checks request shape and that model output stays bounded."""
import json
from types import SimpleNamespace

from app import config, conversation, llm, safety


class FakeMessages:
    def __init__(self, replies):
        self.replies, self.calls = replies, []

    def create(self, **kw):
        self.calls.append(kw)
        text = self.replies.pop(0)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=text)], stop_reason="end_turn", model=kw["model"])


def fake(monkeypatch, replies):
    msgs = FakeMessages(replies)
    monkeypatch.setattr(config, "RAFIK_OFFLINE", False)
    monkeypatch.setattr(llm, "_client", SimpleNamespace(beta=SimpleNamespace(messages=msgs), messages=msgs))
    return msgs


def test_structured_extraction_uses_json_schema(monkeypatch):
    msgs = fake(monkeypatch, [json.dumps({"fatigue": 8, "pain": None, "mood": 4, "sleep": 15, "summary": "tired",
                                          "question_for_doctor": None})])
    out = conversation.extract_checkin("I'm exhausted and a bit down")
    assert out["fatigue"] == 8 and out["mood"] == 4 and out["sleep"] is None   # 15 is out of range, dropped
    call = msgs.calls[0]
    assert call["model"] == config.RAFIK_MODEL and call["output_config"]["format"]["type"] == "json_schema"
    assert call["fallbacks"] == "default"


def test_classifier_catches_paraphrase(monkeypatch):
    fake(monkeypatch, [json.dumps({"category": "SAFE-SUICIDE-01", "confidence": 0.8, "reason": "indirect"})])
    hit = safety.check("I don't see the point of anything anymore")
    assert hit and hit["id"] == "SAFE-SUICIDE-01" and hit["layer"] == "classifier" and hit["script"] == "crisis"


def test_model_reassurance_is_replaced(monkeypatch):
    fake(monkeypatch, ["Don't worry, that's probably just the heat."])
    call = {"context": {"lang": "en"}, "transcript": []}
    out = conversation.warm_ack(call, {"display_name": "Amira", "age": 58, "city": "Sfax"}, "I felt odd today")
    assert out and "worry" not in out.lower() and "probably" not in out.lower()   # offline companion line instead


def test_api_failure_falls_back(monkeypatch):
    import anthropic
    import httpx

    class Boom:
        def create(self, **kw):
            raise anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com"))
    monkeypatch.setattr(config, "RAFIK_OFFLINE", False)
    monkeypatch.setattr(llm, "_client", SimpleNamespace(beta=SimpleNamespace(messages=Boom()), messages=Boom()))
    assert conversation.extract_checkin("fine")["extracted_by"] == "offline-rules"
