"""Check the AI model key in .env (Claude or Gemini) without printing it: python scripts/llm_check.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import config, conversation, llm  # noqa: E402

if not llm.available():
    print("No AI key found (ANTHROPIC_API_KEY or GEMINI_API_KEY): Rafik uses its built-in lines.")
    sys.exit(1)
print("Provider:", llm.provider(), "| model asked:", llm.model_name())
call = {"context": {"lang": "en", "date": conversation.local_now().date().isoformat()}, "transcript": [], "state": {}}
patient = {"display_name": "Amira", "age": 58, "city": "Sfax", "plan": {"conditions": ["t2d"]}}
for text in ["I feel a bit lonely today, my daughter moved to France.", "My grandson won his football match!"]:
    out = llm.chat(conversation._system(call, patient), [{"role": "user", "content": text}], max_tokens=200)
    print("PATIENT:", text)
    print("RAFIK:  ", out if out else "(no answer: the key or model did not work)")
    if not out:
        sys.exit(2)
    safe, blocked = conversation.filtered(out, "(filtered)")
    print("        filter:", "blocked, built-in line used" if blocked else "passed")
print("Model used:", llm.LAST_MODEL_USED)
print("OK")
