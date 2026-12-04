"""Thin wrapper around the language model: Claude (official Anthropic SDK), or Google
Gemini over its REST API when only a Gemini key is set.

If no API key is configured, or a call fails, functions return None and callers
use their offline, rule-based fallback. The model never decides medical content.
"""
from __future__ import annotations

import json
import logging

from . import config

log = logging.getLogger("rafik.llm")
_client = None
LAST_MODEL_USED: str | None = None


def available() -> bool:
    return not config.RAFIK_OFFLINE


def provider() -> str:
    return config.LLM_PROVIDER or "anthropic"


def model_name() -> str:
    return config.GEMINI_MODEL if provider() == "gemini" else config.RAFIK_MODEL


# --------------------------------------------------------------------------
# Gemini (REST, no extra dependency)
# --------------------------------------------------------------------------
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
GEMINI_FALLBACK_MODELS = ["gemini-flash-lite-latest", "gemini-3.1-flash-lite", "gemini-flash-latest"]
GEMINI_BUSY = (429, 500, 502, 503, 504)
_gemini_model: str | None = None
_RETIRED: set[str] = set()


def _retired(model: str) -> bool:
    return model in _RETIRED


def _gemini_parts(content) -> list[dict]:
    if isinstance(content, str):
        return [{"text": content}]
    parts = []
    for b in content:
        if b.get("type") == "text":
            parts.append({"text": b["text"]})
        elif b.get("type") in ("image", "document"):
            src = b["source"]
            parts.append({"inline_data": {"mime_type": src["media_type"], "data": src["data"]}})
    return parts


def _gemini(system: str, messages: list[dict], max_tokens: int, json_mode: bool = False, timeout: float = 9) -> str | None:
    """One Gemini call. Returns the text, or None on any failure (callers fall back)."""
    global _gemini_model, LAST_MODEL_USED
    import httpx
    contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": _gemini_parts(m["content"])}
                for m in messages]
    # Keep chat varied but restrained so it stays closer to the patient's latest message.
    gen = {"maxOutputTokens": max(max_tokens, 256) * 4, "temperature": 0.3 if json_mode else 0.55,
           "thinkingConfig": {"thinkingLevel": "minimal"}}  # Gemini 3 rejects thinkingBudget 0
    if json_mode:
        gen["responseMimeType"] = "application/json"
    # REST JSON uses lowerCamelCase (systemInstruction); snake_case can be rejected as an unknown field.
    body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents, "generationConfig": gen}
    # When Google is busy (503/429) or a model is retired (404), try the next model, so a
    # call is never left without a reply; at most 3 tries, short timeouts (serverless limit).
    first = _gemini_model or config.GEMINI_MODEL
    models = [first] + [m for m in [config.GEMINI_MODEL] + GEMINI_FALLBACK_MODELS if m != first]
    models = list(dict.fromkeys(models))[:3]
    for model in models:
        try:
            r = httpx.post(GEMINI_URL.format(model=model), json=body, timeout=timeout,
                           headers={"x-goog-api-key": config.GEMINI_API_KEY})
            if r.status_code == 400 and "thinkingConfig" in gen:  # Google's 400 doesn't always name the field
                gen.pop("thinkingConfig", None)
                r = httpx.post(GEMINI_URL.format(model=model), json=body, timeout=timeout,
                               headers={"x-goog-api-key": config.GEMINI_API_KEY})
        except httpx.HTTPError as e:
            log.warning("Gemini %s failed: %s", model, type(e).__name__)
            continue
        if r.status_code == 404:
            _RETIRED.add(model)
        if r.status_code == 404 or r.status_code in GEMINI_BUSY:
            log.warning("Gemini %s returned HTTP %s, trying another model", model, r.status_code)
            continue
        if r.status_code != 200:
            log.warning("Gemini returned HTTP %s", r.status_code)
            return None
        if model != first and first == config.GEMINI_MODEL and _retired(first):
            _gemini_model = model   # only a retired model is skipped for good; a busy one is tried first again next time
        LAST_MODEL_USED = model
        try:
            cand = r.json()["candidates"][0]
            if cand.get("finishReason") in ("SAFETY", "RECITATION", "PROHIBITED_CONTENT", "BLOCKLIST"):
                return None
            if cand.get("finishReason") == "MAX_TOKENS":
                log.warning("Gemini %s exhausted its output token limit", model)
                return None
            return "".join(p.get("text", "") for p in cand["content"]["parts"]).strip() or None
        except (KeyError, IndexError, ValueError):
            return None
    log.warning("No Gemini model available")
    return None


def _schema_hint(schema: dict) -> str:
    return ("\n\nReply with ONLY a JSON object (no markdown) that matches this JSON schema:\n" + json.dumps(schema))


def _valid(obj, schema: dict) -> bool:
    """Validate the subset of JSON Schema used by this app before consuming model output."""
    expected = schema.get("type")
    if isinstance(expected, list):
        if not any(_valid(obj, {**schema, "type": t}) for t in expected):
            return False
    elif expected == "object":
        if not isinstance(obj, dict) or not all(k in obj for k in schema.get("required", [])):
            return False
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False and any(k not in props for k in obj):
            return False
        return all(k not in props or _valid(v, props[k]) for k, v in obj.items())
    elif expected == "array":
        if not isinstance(obj, list):
            return False
        item_schema = schema.get("items")
        return item_schema is None or all(_valid(v, item_schema) for v in obj)
    elif expected == "string":
        if not isinstance(obj, str):
            return False
    elif expected == "integer":
        if isinstance(obj, bool) or not isinstance(obj, int):
            return False
    elif expected == "number":
        if isinstance(obj, bool) or not isinstance(obj, (int, float)):
            return False
    elif expected == "boolean":
        if not isinstance(obj, bool):
            return False
    elif expected == "null" and obj is not None:
        return False
    if "enum" in schema and obj not in schema["enum"]:
        return False
    return True


def client():
    global _client
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY or None)
    return _client


def _create(**kwargs):
    """Call the Messages API with server-side refusal fallbacks enabled.

    Falls back to a plain request if the account or SDK does not accept the
    fallbacks beta, so the demo keeps working either way.
    """
    global LAST_MODEL_USED
    import anthropic
    try:
        resp = client().beta.messages.create(
            betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
    except (anthropic.BadRequestError, TypeError) as e:
        log.info("fallbacks beta not accepted (%s); retrying without it", e)
        resp = client().messages.create(**kwargs)
    LAST_MODEL_USED = getattr(resp, "model", config.RAFIK_MODEL)
    if resp.stop_reason == "refusal":
        log.warning("model declined the request")
        return None
    return resp


def _text(resp) -> str:
    return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()


def structured(system: str, user, schema: dict, max_tokens: int = 1500, effort: str = "low", timeout: float | None = None) -> dict | None:
    """Return JSON matching `schema`, or None in offline mode / on error."""
    if not available():
        return None
    content = user if isinstance(user, list) else [{"type": "text", "text": user}]
    if provider() == "gemini":
        out = _gemini(system + _schema_hint(schema), [{"role": "user", "content": content}], max_tokens,
                       json_mode=True, timeout=timeout or 9)
        if not out:
            return None
        try:
            obj = json.loads(out.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
        except json.JSONDecodeError:
            log.warning("Gemini returned invalid JSON")
            return None
        return obj if _valid(obj, schema) else None
    import anthropic
    try:
        resp = _create(
            model=config.RAFIK_MODEL, max_tokens=max_tokens, system=system,
            messages=[{"role": "user", "content": content}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        )
        if resp is None:
            return None
        return json.loads(_text(resp))
    except (anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.APIStatusError) as e:
        log.warning("Claude call failed: %s", e)
        return None
    except json.JSONDecodeError as e:
        log.warning("Claude returned invalid JSON: %s", e)
        return None


def chat(system: str, messages: list[dict], max_tokens: int = 400, effort: str = "low") -> str | None:
    if not available():
        return None
    if provider() == "gemini":
        return _gemini(system, messages, max_tokens)
    import anthropic
    try:
        resp = _create(model=config.RAFIK_MODEL, max_tokens=max_tokens, system=system, messages=messages,
                       output_config={"effort": effort})
        return _text(resp) if resp is not None else None
    except (anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.APIStatusError) as e:
        log.warning("Claude call failed: %s", e)
        return None


def image_block(b64: str, media_type: str) -> dict:
    return {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": b64}}


def document_block(b64: str) -> dict:
    return {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": b64}}
