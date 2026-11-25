"""Groq-backed AI helpers: medicine lookup (fallback) and chat.

The lookup asks the model to confirm the input is a real medicine, so
queries like "pain relief" or OCR noise don't become fake medicine pages.
Successful lookups are cached in datasets/ai_learned.json, never written
into the main catalogue.
"""

import json
import os
import re
import threading

from openai import OpenAI

MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
CACHE_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "datasets", "ai_learned.json")

client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY") or "missing-key",
    base_url="https://api.groq.com/openai/v1",
    timeout=45,
    max_retries=1,
)

_lock = threading.Lock()
_cache = {}
if os.path.exists(CACHE_FILE):
    try:
        with open(CACHE_FILE, encoding="utf-8") as f:
            _cache = json.load(f)
    except (OSError, ValueError):
        _cache = {}


class AIUnavailable(Exception):
    """The AI service could not be reached or returned an error."""


LOOKUP_PROMPT = """You identify medicines sold in India.
Reply with ONLY a JSON object, no other text:
{
  "is_medicine": true,
  "name": "Brand or generic name as commonly written",
  "composition": "Active ingredients with strengths, comma separated",
  "uses": ["short point", "..."],
  "side_effects": ["short point", "..."],
  "precautions": ["short point", "..."]
}
If the input is not a real medicine (a symptom, a company name, random text),
reply {"is_medicine": false}. Do not guess a medicine from vague text.
Keep each point under 12 words. Use plain language."""

CHAT_PROMPT = """You are Khurakh's medicine assistant. Explain medicines in simple language
for people without medical training. Use short paragraphs and bullet lists; do not
use tables. Never diagnose or prescribe doses for a specific person. End by suggesting
they confirm with a doctor or pharmacist when the question involves taking a medicine."""


MAX_CACHE_ENTRIES = 5000


def _key(text):
    return re.sub(r"\s+", " ", str(text).lower()).strip()[:100]


def is_cached(query):
    """True if a lookup for this query is already cached (no AI call needed)."""
    return _key(query) in _cache


def _as_bullets(value):
    if isinstance(value, list):
        items = [str(v).strip() for v in value if str(v).strip()]
        return "\n".join(f"- {v}" for v in items)
    return str(value or "").strip()


def _parse_json(text):
    text = (text or "").strip()
    fenced = re.search(r"\{.*\}", text, re.DOTALL)
    return json.loads(fenced.group(0) if fenced else text)


def lookup(query, ocr_text=None):
    """Return a medicine dict, None if the query isn't a medicine.
    Raises AIUnavailable if the AI service fails."""
    key = _key(query)
    if key in _cache:
        return _cache[key]

    user = f"Medicine: {query}"
    if ocr_text:
        user += f"\nFull text read from the medicine strip: {ocr_text}"
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": LOOKUP_PROMPT}, {"role": "user", "content": user}],
            response_format={"type": "json_object"},
        )
        data = _parse_json(response.choices[0].message.content)
    except Exception as exc:  # network, auth, model or JSON errors
        print("AI lookup failed:", exc)
        raise AIUnavailable(str(exc)) from exc

    if not data.get("is_medicine") or not str(data.get("name", "")).strip():
        return None

    medicine = {
        "name": str(data["name"]).strip(),
        "composition": str(data.get("composition", "")).strip(),
        "uses": _as_bullets(data.get("uses")),
        "side_effects": _as_bullets(data.get("side_effects")),
        "precautions": _as_bullets(data.get("precautions")),
    }
    with _lock:
        if len(_cache) >= MAX_CACHE_ENTRIES:
            _cache.pop(next(iter(_cache)))  # drop the oldest entry
        _cache[key] = medicine
        try:
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(_cache, f, ensure_ascii=False, indent=1)
        except OSError as exc:
            print("Could not save AI cache:", exc)
    return medicine


def chat(message):
    """Return the assistant's reply. Raises AIUnavailable on failure."""
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": CHAT_PROMPT}, {"role": "user", "content": message}],
        )
        return response.choices[0].message.content or ""
    except Exception as exc:
        print("AI chat failed:", exc)
        raise AIUnavailable(str(exc)) from exc
