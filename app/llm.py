"""Thin wrapper around the Claude API (official Anthropic SDK).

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


def structured(system: str, user, schema: dict, max_tokens: int = 1500, effort: str = "low") -> dict | None:
    """Return JSON matching `schema`, or None in offline mode / on error."""
    if not available():
        return None
    import anthropic
    content = user if isinstance(user, list) else [{"type": "text", "text": user}]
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
