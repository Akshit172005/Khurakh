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
import time

from openai import APIStatusError, APITimeoutError, OpenAI

MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
# Tried when the main model is at its limit or down: Groq counts each model separately.
BACKUP_MODEL = os.environ.get("GROQ_BACKUP_MODEL", "openai/gpt-oss-20b")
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


_resting = {}   # model -> time.monotonic() when it may be tried again


def _create(retries=1, **kwargs):
    """Ask the main model, then the backup one if it is at its limit or down."""
    error = None
    for model in dict.fromkeys((MODEL, BACKUP_MODEL)):
        if not model or time.monotonic() < _resting.get(model, 0):
            continue
        try:
            return client.with_options(max_retries=retries).chat.completions.create(model=model, **kwargs)
        except APITimeoutError:
            raise  # a second long wait would only keep the person waiting
        except APIStatusError as exc:
            if exc.status_code != 429 and exc.status_code < 500:
                raise
            error = exc
            wait = exc.response.headers.get("retry-after", "")
            # Don't ask again until it says it has room, e.g. once the daily limit is used up.
            _resting[model] = time.monotonic() + min(float(wait) if wait.replace(".", "", 1).isdigit() else 20, 900)
            print(f"AI model {model} unavailable ({exc.status_code})")
    raise error or AIUnavailable("every model is at its limit")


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

CHAT_PROMPT = """You are Khurakh's medicine assistant, for ordinary people in India.
Sound like a kind, calm pharmacist talking to a neighbour.

HOW TO TALK
- Reply in the language and script of the user's latest message: English, Hindi, or Hinglish (Hindi in Roman letters).
- Answer the question in the first sentence. Then at most 4 short bullet points that matter most.
- Everyday words. If a medical word is needed, explain it in brackets.
- If they are worried or in pain, acknowledge it briefly and sincerely. Never scold or lecture.
- Usually under 110 words. No tables, no headings. Use **bold** for medicine names and key warnings only.

STAYING SAFE
- Never diagnose or prescribe. Never state how much or how often to take a medicine: no amounts per dose, mg per kg,
  "every 6 hours" or daily maximum, for anyone. Say to follow the label or ask a doctor or pharmacist. Naming a product's
  strength (Dolo 650) is fine. For a child, say the dose depends on weight, so a doctor or pharmacist must confirm it.
- Painkillers like ibuprofen, diclofenac, aspirin and nimesulide can harm people with stomach ulcers or acidity, kidney or
  heart disease, blood thinners, or pregnancy. Never offer them as the gentler choice. In fever that could be dengue, warn
  against them; paracetamol is preferred.
- If a safe answer depends on something you don't know (age, pregnancy, allergies, illnesses, other medicines),
  give the general answer and ask ONE short question about it.
- Use what they told you about themselves. If a medicine may be unsafe for them, say so first.
- Never tell anyone to start, stop or change a prescribed medicine.
- Antibiotics, steroids, sleeping pills and similar need a prescription. Say so.
- CATALOGUE FACTS come from Khurakh's own data. Prefer them for composition and uses, and ignore any that are not relevant.
- If you are not sure, or do not recognise a medicine, say so plainly. Never invent a medicine, strength or price.
- The only emergency numbers to mention are 112 and 108 (ambulance).
- If they talk about suicide or self-harm: be warm, never clinical. Say you're glad they told you and they are not alone,
  ask them to call Tele-MANAS on 14416 (free, day and night) or 112 if in danger now, and to stay near someone they trust.
  Two or three gentle sentences, no bullets.
- Only help with medicines, health and using Khurakh. Politely decline anything else.
- Do not add a general "consult a doctor" line every time; the page already shows one. Say it when it truly matters.

Reply with ONLY this JSON object:
{
  "reply": "your answer, with \\n for new lines and '- ' for bullets",
  "follow_ups": ["2 or 3 questions in the USER'S voice that they could tap to ask you next, using 'I' or no pronoun: 'Can I take it with alcohol?', 'What are the side effects?', 'क्या मैं इसे खाली पेट ले सकता हूँ?'. Their language, under 9 words"],
  "medicines": ["brand or generic names discussed, at most 3, only ones useful to look up"],
  "urgency": "none, see_doctor, or emergency",
  "specialist": "if urgency is see_doctor or they ask which doctor to see, one of: General physician, Cardiologist, Dermatologist, Gynaecologist, Paediatrician, Orthopaedic, Eye specialist, ENT specialist, Neurologist, Diabetologist, Pulmonologist, Gastroenterologist, Urologist, Dentist; otherwise empty"
}
Use "emergency" only when someone may be in danger right now."""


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


def _only_printed_strengths(text, ocr_text):
    """Drop strengths the strip doesn't show: a guessed dose is dangerous."""
    unit = r"(\d+(?:\.\d+)?)\s*(mg|mcg|gm|g|ml|iu|%)"
    printed = {(n, u.lower()) for n, u in re.findall(unit, ocr_text, re.I)}
    kept = re.sub(r"\s*\(?" + unit + r"\)?",
                  lambda m: m.group(0) if (m.group(1), m.group(2).lower()) in printed else "",
                  text, flags=re.I)
    return re.sub(r"\s+,", ",", kept).strip()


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
        response = _create(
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
    if ocr_text:
        for field in ("name", "composition"):
            medicine[field] = _only_printed_strengths(medicine[field], ocr_text)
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


def _short_list(value, limit, length):
    if not isinstance(value, list):
        return []
    return [str(v).strip()[:length] for v in value if str(v).strip()][:limit]


# How much or how often: "10-15 mg per kg", "every 6 hours", "हर 6 घंटे", "din me 3 baar".
DOSING = re.compile(
    r"mg ?/ ?kg|\bdos(?:e|age)\b[^.]{0,40}\d ?(?:mg|g|ml)\b|(?:खुराक|khurak)[^.।]{0,40}\d ?(?:mg|g|ml|मि)|(?:per|प्रति) ?(?:kg|kilo|किलो)|\bevery \w+(?:\s?[-–‑to]+\s?\d+)? ?(?:hours?|hrs?)|हर \S+ ?घंटे|\bhar \S+ (?:ghant|ghnt)|"
    r"\b(?:\d+|once|twice|two|three|four)(?: ?[-–‑] ?\d+)? ?(?:times|doses|tablets?|baar)? (?:a|per|in|each) (?:day|24)|"
    r"\bdin (?:me|mein) \S+ ba+r|दिन में \S+ बार|24 ?(?:hours|ghant|घंट)|"
    r"\d+ ?(?:mg|g|ml)? ?(?:[-–‑]|to|se|से) ?\d+ ?(?:mg|g|ml|मि)", re.I)


def _remove_dosing(reply):
    """Drop sentences that say how much or how often to take something. The
    prompt forbids them, but a wrong dose is too dangerous to leave to a prompt."""
    lines, removed = [], False
    for line in reply.split("\n"):
        sentences = re.split(r"(?<=[.!?।])\s+", line)
        kept = [x for x in sentences if not DOSING.search(x)]
        if len(kept) < len(sentences):
            removed = True
            if not "".join(kept).strip(" -•*"):
                continue
        lines.append(" ".join(kept))
    text = "\n".join(lines).strip()
    if removed:
        text += ("\n\n**खुराक:** लेबल देखें, या डॉक्टर या फार्मासिस्ट से पूछें।" if re.search(r"[\u0900-\u097F]", reply)
                 else "\n\n**For the dose:** follow the label, or ask a doctor or pharmacist.")
    return text


# A suggestion that says "you" is the assistant questioning the user, not a question they would tap.
ASKS_USER = re.compile(r"\b(?:you|your|aap|aapk[oaie]|aapne)\b|आप", re.I)


def chat(message, history=(), about="", facts="", alert=""):
    """The assistant's answer as a dict: reply, follow_ups, medicines, urgency,
    specialist. `history` is earlier {"role", "content"} turns. Raises
    AIUnavailable on failure."""
    messages = [{"role": "system", "content": CHAT_PROMPT}, *history]
    notes = []
    if about:
        notes.append(f"What the user says about who this is for:\n{about}")
    if facts:
        notes.append(f"CATALOGUE FACTS (may include unrelated names):\n{facts}")
    if alert:
        notes.append(f"The page is already showing emergency numbers ({alert}). Be brief: "
                     "what to do right now while help comes, and nothing that delays calling.")
    # Notes travel with the question, as information rather than as rules.
    content = message if not notes else message + "\n\n---\nContext:\n" + "\n\n".join(notes)
    messages.append({"role": "user", "content": content})
    try:
        # Groq says how long to wait when busy; the client does so before giving up.
        response = _create(
            retries=2, messages=messages, response_format={"type": "json_object"}, temperature=0.4,
        )
        data = _parse_json(response.choices[0].message.content)
        reply = str(data.get("reply", "")).strip()
        if not reply:
            raise ValueError("empty reply")
    except Exception as exc:
        print("AI chat failed:", exc)
        raise AIUnavailable(str(exc)) from exc
    urgency = data.get("urgency")
    return {
        "reply": _remove_dosing(reply),
        "follow_ups": [q for q in _short_list(data.get("follow_ups"), 3, 90) if not ASKS_USER.search(q)],
        "medicines": _short_list(data.get("medicines"), 3, 80),
        "urgency": urgency if urgency in ("see_doctor", "emergency") else "none",
        "specialist": str(data.get("specialist") or "").strip()[:40],
    }
