"""Khurakh API: medicine search, strip scanning (OCR), categories and chat."""

import asyncio
import math
import os
import re
from functools import lru_cache
import tempfile
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load secrets and settings from backend/.env (kept out of git) before
# importing modules that read them.
_ENV_FILE = os.path.join(BASE_DIR, ".env")
if os.path.exists(_ENV_FILE):
    with open(_ENV_FILE, encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _name, _value = _line.split("=", 1)
                os.environ[_name.strip()] = _value.strip().strip('"').strip("'")

from services import ai  # noqa: E402
from services.dataset import load_dataset  # noqa: E402
from services.hindi_names import to_english  # noqa: E402
from services.matcher import COMBINED_STRENGTHS, MedicineIndex, missing_ingredients, normalize, parse_ingredients  # noqa: E402
try:  # Server-side OCR is optional: EasyOCR needs about 1 GB of memory.
    from services.ocr_service import read_lines  # noqa: E402
except ImportError:
    read_lines = None
from services.places import Places  # noqa: E402
from services.everyday_words import EVERYDAY_WORDS  # noqa: E402
from services import interactions, plain_answer, security, triage  # noqa: E402
from services.stores import TYPES as STORE_TYPES, Stores  # noqa: E402

# -------------------------------
# APP
# -------------------------------
# Interactive API docs at /docs; set ENABLE_DOCS=0 in .env to hide them when sharing publicly.
_docs = os.environ.get("ENABLE_DOCS", "1") != "0"
app = FastAPI(title="Khurakh API", docs_url="/docs" if _docs else None,
              redoc_url=None, openapi_url="/openapi.json" if _docs else None)

# The website is served from this same origin, so CORS is only needed for the
# optional separate dev server on port 5500.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

API_PATHS = ("/search", "/upload", "/identify", "/chat", "/classes", "/class", "/cities", "/places", "/stores", "/health", "/medicine", "/interactions")
MAX_BODY_BYTES = security.MAX_UPLOAD_BYTES + 1024 * 1024  # upload + form overhead


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    path = request.url.path
    # Refuse oversized bodies before they are read or spooled to disk.
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
        response = JSONResponse({"detail": "Request too large."}, status_code=413)
    elif path.startswith(API_PATHS):
        try:
            security.check_rate(request, "api")
            response = await call_next(request)
        except HTTPException as exc:
            response = JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    else:
        response = await call_next(request)
    security.add_security_headers(path, response.headers)
    return response

# -------------------------------
# DATA
# -------------------------------
DATASET_FILE = os.environ.get("DATASET_FILE") or os.path.join("..", "datasets", "medicines.csv.gz")
DATASET_PATH = DATASET_FILE if os.path.isabs(DATASET_FILE) else os.path.normpath(os.path.join(BASE_DIR, DATASET_FILE))

df = load_dataset(DATASET_PATH)
index = MedicineIndex(df)
class_key = df["therapeutic_class"].str.strip().str.lower()
places = Places(os.path.normpath(os.path.join(BASE_DIR, "..", "datasets", "places.csv")))
stores = Stores(os.path.normpath(os.path.join(BASE_DIR, "..", "datasets", "pharmacies.csv")))

EMPTY = {"", "nan", "n/a", "na", "none", "not available"}
CLASS_NAMES = set(class_key) - EMPTY
MAX_QUERY = 100          # characters accepted in a search or filter
OCR_SLOTS = asyncio.Semaphore(2)  # at most 2 scans read at once (CPU heavy)


def _short(text, limit=MAX_QUERY):
    return str(text or "").strip()[:limit]


def _looks_like_medicine_name(query):
    """Only short, word-like queries go to the paid AI lookup."""
    words = query.split()
    return 2 <= len(query) <= 60 and len(words) <= 6 and any(c.isalpha() for c in query)


def _clean(value):
    parts = [p.strip() for p in str(value or "").split(",")]
    return ", ".join(p for p in parts if p.lower() not in EMPTY)


def _alternatives_for(name, composition, substitutes=""):
    subs = [s.strip() for s in str(substitutes or "").split(",") if s.strip().lower() not in EMPTY]
    if subs:
        return subs[:3]
    ingredients = parse_ingredients(composition)
    return index.same_ingredient(ingredients[0], limit=3, exclude=name) if ingredients else []


def row_payload(i, score=None):
    row = df.iloc[i]
    composition = _clean(f"{row['composition']}, {row['composition2']}")
    return {
        "name": row["name"],
        "price": row["price"],
        "composition": composition,
        "uses": _clean(row["uses"]),
        "side_effects": _clean(row["side_effects"]),
        "precautions": "",
        "alternatives": _alternatives_for(row["name"], composition, row["substitutes"]),
        "composition_inferred": row["composition_inferred"].lower() == "yes",
        # "full": complete list. "worked_out": third ingredient taken from identical medicines.
        # "varies": makers sell different ingredients under this name. "": first two at most.
        "composition_status": row["composition_status"],
        "missing_ingredients": 0 if row["composition_status"] == "full" else missing_ingredients(row["name"], composition),
        "habit_forming": row["habit_forming"].lower() == "yes",
        "action_class": row["action_class"],
        "manufacturer": row["manufacturer"],
        "therapeutic_class": row["therapeutic_class"],
        "score": round(float(score), 1) if score is not None else None,
        "source": "database",
    }


def _ai_list(value):
    """AI answers sometimes come as "- a\n- b" bullet lists; show them like the catalogue: "a, b"."""
    text = str(value or "")
    if "\n" not in text and not text.lstrip().startswith(("-", "•", "*")):
        return text.strip()
    items = re.split(r"\n|(?:^|\s)[-•*]\s+", text)
    return ", ".join(item.strip(" ,;-•*") for item in items if item.strip(" ,;-•*"))


def ai_payload(medicine):
    return {
        "name": medicine["name"],
        "price": "",
        "composition": medicine.get("composition", ""),
        "uses": _ai_list(medicine.get("uses", "")),
        "side_effects": _ai_list(medicine.get("side_effects", "")),
        "precautions": medicine.get("precautions", ""),
        "alternatives": _alternatives_for(medicine["name"], medicine.get("composition", "")),
        "score": None,
        "source": "ai",
    }


# -------------------------------
# HEALTH
# -------------------------------
@app.get("/health")
def health():
    return {"status": "ok", "medicines": len(df), "ai_model": ai.MODEL, "server_ocr": read_lines is not None}


# -------------------------------
# SEARCH
# -------------------------------
CONFIDENT_MATCH = 85  # exact name, exact brand or name prefix (see services/matcher.py)


@app.get("/search")
def search(query: str):
    """Catalogue matches only (instant). The website shows the AI summary in a
    separate section from /search/ai; `ai_suggested` says whether to load it
    straight away: no catalogue match, or only typo/ingredient guesses, which
    may be a different medicine from the one typed."""
    query = _short(query)
    if len(query) < 2:
        return {"results": [], "ai_available": False, "ai_suggested": False}
    matches = index.search(query, limit=10)
    best = max((score for _, score in matches), default=0)
    ai_available = _looks_like_medicine_name(query)
    return {
        "results": [row_payload(i, score) for i, score in matches],
        "ai_available": ai_available,
        "ai_suggested": ai_available and best < CONFIDENT_MATCH,
    }


@app.get("/search/ai")
def search_ai(request: Request, query: str):
    """An AI summary of exactly what was typed. The model first checks the
    text is a real medicine, so symptoms or noise never become a medicine page."""
    query = _short(query)
    if not _looks_like_medicine_name(query):
        return {"status": "not_a_medicine"}
    if not ai.is_cached(query) and not security.check_ai_budget(request):
        return {"status": "busy"}
    try:
        medicine = ai.lookup(query)
    except ai.AIUnavailable:
        return {"status": "unavailable"}
    if not medicine:
        return {"status": "not_a_medicine"}
    return {"status": "ok", "medicine": ai_payload(medicine)}


# -------------------------------
# SCAN (OCR)
# -------------------------------
@app.post("/upload")
async def upload_image(request: Request, file: UploadFile = File(...)):
    """Identify a medicine from a photo, read on the server with EasyOCR.
    Only available where EasyOCR is installed (requirements-ocr.txt); the
    website reads photos in the browser and calls /identify instead."""
    if read_lines is None:
        raise HTTPException(status_code=501, detail="Photo reading is done in the browser on this server; use /identify.")
    security.check_rate(request, "upload")

    data = await file.read(security.MAX_UPLOAD_BYTES + 1)
    if len(data) > security.MAX_UPLOAD_BYTES:
        return {"source": "error", "message": "That image is too large. Please use one under 10 MB."}
    # Check the bytes are a real image of sane size; the browser's type and name aren't trusted.
    try:
        suffix = security.inspect_image(data)
    except ValueError as exc:
        return {"source": "error", "message": str(exc)}

    # Random temp name: never use the uploaded filename for paths.
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(data)
        temp_path = tmp.name
    try:
        # OCR is slow and CPU heavy: run it off the event loop, two at a time.
        async with OCR_SLOTS:
            lines = [text for text, _ in await run_in_threadpool(read_lines, temp_path)]
    finally:
        os.remove(temp_path)

    return _identify(request, lines)


class IdentifyRequest(BaseModel):
    lines: list[str] = Field(max_length=60)


@app.post("/identify")
def identify_text(request: Request, req: IdentifyRequest):
    """Identify a medicine from text lines read in the browser (Tesseract.js),
    so the server needs no OCR model."""
    security.check_rate(request, "upload")
    lines = [line.strip()[:200] for line in req.lines if line and line.strip()]
    return _identify(request, lines)


def _strength_unclear(medicine, read_text):
    """True when none of the product's strengths were read on the strip, so the
    brand is right but it may be a different strength of it."""
    strengths = set(re.findall(r"\d+(?:\.\d+)?", f"{medicine['name']} {medicine['composition']}"))
    read = set(re.findall(r"\d+(?:\.\d+)?", read_text))
    read |= {str(int(float(g) * 1000)) for g in re.findall(r"(\d+(?:\.\d+)?)\s*g(?:m|ram)?\b", read_text, re.I)}
    return bool(strengths) and not strengths & read


def _identify(request, lines):
    """Shared by /upload (server OCR) and /identify (browser OCR)."""
    read_text = " | ".join(lines)
    if not lines:
        return {"source": "not_found", "message": "No text could be read from the photo.", "read_text": ""}

    found = index.identify(lines)
    if found["row"] is not None:
        medicine = row_payload(found["row"])
        medicine["strength_unclear"] = _strength_unclear(medicine, read_text)
        return {"source": "database", "medicine": medicine, "confidence": found["confidence"], "read_text": read_text}

    brand_word = found["brand_word"]
    if brand_word and (ai.is_cached(brand_word) or security.check_ai_budget(request)):
        try:
            medicine = ai.lookup(brand_word, ocr_text=read_text[:500])
            if medicine:
                return {"source": "ai", "medicine": ai_payload(medicine), "read_text": read_text}
        except ai.AIUnavailable:
            pass

    message = "We couldn't identify the medicine."
    if found["generic"]:
        message += f" The strip mentions {found['generic'].title()}; try searching for it."
    return {"source": "not_found", "message": message, "read_text": read_text, "generic": found["generic"]}


# -------------------------------
# CATEGORIES
# -------------------------------
@app.get("/classes")
def list_classes():
    counts = class_key[~class_key.isin(EMPTY)].value_counts()
    return {"classes": [{"name": name.upper(), "count": int(count)} for name, count in counts.items()]}


def _uses_of(text):
    """The separate conditions in a "uses" cell; commas inside brackets don't split."""
    return [u.strip() for u in re.split(r",(?![^(]*\))", str(text)) if u.strip().lower() not in EMPTY]


@lru_cache(maxsize=64)
def _class_index(key):
    """Rows of one category, best to show first, and which of them treat what."""
    # Medicines still on sale with a listed price come first.
    ranked = sorted(df.index[class_key == key], key=lambda i: (
        index.discontinued[i],
        df.at[i, "price"] == "",
        len(df.at[i, "name"]),
    ))
    by_use = {}
    for i in ranked:
        for use in dict.fromkeys(u.lower() for u in _uses_of(df.at[i, "uses"])):
            by_use.setdefault(use, []).append(i)
    return ranked, by_use


@app.get("/class")
def medicines_by_class(name: str, use: str = "", limit: int = 24):
    key = _short(name).lower()
    # Only real categories are worth remembering.
    ranked, by_use = _class_index(key) if key in CLASS_NAMES else ([], {})
    rows = by_use.get(_short(use).lower(), []) if use.strip() else ranked
    top = sorted(by_use.items(), key=lambda kv: -len(kv[1]))[:12]
    return {
        "total": len(rows),
        "class_total": len(ranked),
        "uses": [{"name": u[:1].upper() + u[1:], "count": len(r)} for u, r in top],
        "results": [row_payload(i) for i in rows[: max(1, min(limit, 100))]],
    }


# -------------------------------
# ONE MEDICINE, AND MEDICINES TOGETHER
# -------------------------------
row_of_name = {}
for _i, _name in enumerate(df["name"]):
    row_of_name.setdefault(str(_name).strip().lower(), _i)


@app.get("/medicine")
def medicine_by_name(name: str):
    """The catalogue entry with exactly this name, so a medicine's page can be opened from a link."""
    i = row_of_name.get(_short(name, 200).lower())
    if i is None:
        raise HTTPException(status_code=404, detail="No medicine with that name.")
    return {"medicine": row_payload(i)}


def _maybe(i, composition):
    """Ingredients this entry probably has but doesn't list. The source data holds two at most:
    go by its own substitutes that have the same two and more, or for an entry with none
    (plain "Crocin") by what most products of the brand contain."""
    listed = {interactions.canonical(x) for x in index.ingredients[i]}
    if not composition:
        rows = index.by_base.get(index.name_n[i].split()[0], []) if index.name_n[i] else []
        others = [set(index.ingredients[r]) for r in rows if index.ingredients[r]]
        return sorted({x for one in others for x in one if sum(x in other for other in others) * 2 > len(others)})
    if df.at[i, "composition_status"] == "full" or len(listed) < 2:
        return []
    extra = set()
    for name in str(df.at[i, "substitutes"]).split(","):
        r = row_of_name.get(name.strip().lower())
        if r is not None:
            other = {interactions.canonical(x): x for x in index.ingredients[r]}
            if listed < set(other):
                extra |= {x for plain, x in other.items() if plain not in listed}
    return sorted(extra)


def _for_check(i):
    row = row_payload(i)
    row["maybe"] = _maybe(i, row["composition"])
    return row


def _unsure_reason(m, listed):
    """Why this medicine couldn't be checked fully, or "" if it could."""
    contents = interactions.contents_of(m)
    if not contents:
        return "no_ingredients"
    if not listed:  # not in the catalogue: written by the AI, or only a name typed by the person
        return "ai" if m["composition"] else "" if interactions.canonical(m["name"]) in contents else "by_name"
    if m["missing_ingredients"]:
        return "missing"
    if m["composition_status"] == "varies":
        return "varies"
    if interactions.is_applied(m["name"], contents, m["composition"]):
        return "applied"
    # Two is all the source can hold, unless the name itself shows two strengths ("100mg/500mg").
    if not m["composition_status"] and len(contents) == 2 and not COMBINED_STRENGTHS.search(m["name"]):
        return "two_only"
    return ""


class ListedMedicine(BaseModel):
    name: str = Field(max_length=200)
    # Used only for medicines outside the catalogue (written by the AI).
    composition: str = Field("", max_length=500)


class InteractionRequest(BaseModel):
    medicines: list[ListedMedicine] = Field(max_length=21)  # a full list plus the one being looked at


@app.post("/interactions")
def check_interactions(req: InteractionRequest):
    """Known clashes between these medicines, from a fixed list (no AI). Nothing is stored.
    `unsure` names the ones that couldn't be checked properly, and why."""
    listed, unsure = [], []
    for m in req.medicines:
        i = row_of_name.get(m.name.strip().lower())
        one = _for_check(i) if i is not None else {"name": m.name, "composition": m.composition}
        listed.append(one)
        reason = _unsure_reason(one, i is not None)
        if reason:
            unsure.append({"name": m.name, "reason": reason})
    return {
        "clashes": interactions.check(listed),
        "unsure": unsure,
        # What the first one is known to clash with, for its own page.
        "known": interactions.known_for(listed[0]["name"], listed[0]["composition"]) if listed else [],
    }


def _valid_coords(lat, lon):
    """Ignore impossible coordinates (NaN, infinity, out of range) instead of crashing."""
    if lat is None or lon is None or not (math.isfinite(lat) and math.isfinite(lon)) \
            or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None, None
    return lat, lon


# -------------------------------
# PHARMACY & LABS (pharmacies, medicine stores, labs, imaging, blood banks)
# -------------------------------
@app.get("/stores/cities")
def store_cities():
    return {"cities": stores.cities(), "types": STORE_TYPES, "source": "© OpenStreetMap contributors"}


@app.get("/stores")
def find_stores(city: str = "", types: str = "", ownership: str = "", q: str = "",
                lat: float | None = None, lon: float | None = None, radius_km: float = 5,
                open_now: bool = False, limit: int = 100):
    wanted = [t for t in _short(types).split(",") if t in STORE_TYPES]
    if ownership not in ("government", "private"):
        ownership = ""
    lat, lon = _valid_coords(lat, lon)
    radius = radius_km if math.isfinite(radius_km) and 0.5 <= radius_km <= 50 else 5
    return stores.search(city=_short(city) or None, types=wanted or None, ownership=ownership or None,
                         q=_short(q) or None, lat=lat, lon=lon, radius_km=radius,
                         open_now=open_now, limit=max(1, min(limit, 200)))


# -------------------------------
# FIND CARE (hospitals, clinics, doctors, dentists, pharmacies)
# -------------------------------
@app.get("/cities")
def list_cities():
    return {"cities": places.cities(), "source": "© OpenStreetMap contributors"}


@app.get("/places")
def find_places(city: str = "", category: str = "", q: str = "", speciality: str = "",
                lat: float | None = None, lon: float | None = None, limit: int = 50):
    if category and category not in ("hospital", "clinic", "doctors", "dentist", "pharmacy"):
        category = ""
    lat, lon = _valid_coords(lat, lon)
    return places.search(city=_short(city) or None, category=category or None, q=_short(q) or None,
                         speciality=_short(speciality) or None, lat=lat, lon=lon,
                         limit=max(1, min(limit, 1000)))


# -------------------------------
# CHAT
# -------------------------------
class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class AboutUser(BaseModel):
    """Optional details about who the medicine is for. Never stored here."""
    age: Literal["", "child", "adult", "senior"] = ""
    pregnant: bool = False
    conditions: str = Field("", max_length=200)
    medicines: str = Field("", max_length=200)


class ChatRequest(BaseModel):
    message: str = Field(max_length=2000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=40)
    about: AboutUser = Field(default_factory=AboutUser)
    lang: Literal["en", "hi"] = "en"  # language of the page, for answers written without the AI


CHAT_MEMORY = 8  # earlier messages sent with each question
AGES = {"child": "A child (under 18)", "adult": "An adult", "senior": "A person over 60"}

def _about_text(about):
    lines = [AGES.get(about.age, "")]
    if about.pregnant:
        lines.append("Pregnant or breastfeeding")
    if about.conditions.strip():
        lines.append(f"Health conditions or allergies: {about.conditions.strip()}")
    if about.medicines.strip():
        lines.append(f"Already takes: {about.medicines.strip()}")
    return "\n".join(f"- {line}" for line in lines if line)


JOINED = re.compile(r"\b(with|together|along|and|after|also|already|plus|sa+th|aur)\b|[+&]|साथ|और", re.I)
MAX_CHECKED = 15    # medicines looked up in one question
MAX_DESCRIBED = 3   # of those, how many are described in full


def _named_products(tokens):
    """Catalogue rows for the brands in a question, each with its (brand rows, variant or strength given)."""
    seen = set()
    for at, word in enumerate(tokens):
        # "Pan D" is listed as "pan-d".
        if f"{word}-{tokens[at + 1] if at + 1 < len(tokens) else ''}" in index.by_base:
            word = f"{word}-{tokens[at + 1]}"
        if len(word) < 3 or word in EVERYDAY_WORDS and len(word) > 3 or word in seen or word not in index.by_base:
            continue
        # "Wellgesic SP" and "Wellgesic TH" differ: keep the variant and strength written next
        # to the brand, up to the next brand ("dolo 650 azithral 500").
        rows, after = index.by_base[word], []
        for t in tokens[at + 1:at + 4]:
            if len(t) > 3 and t not in EVERYDAY_WORDS and not t[0].isdigit() and (t in index.by_base or interactions.canonical(t) in interactions.NAMED):
                break
            if any(t in index.name_n[i].split()[1:] or (t[0].isdigit() and re.search(rf"\b{re.escape(t)}(?:mg|mcg)?\b", index.name_n[i])) for i in rows):
                after.append(t)
        # "pan" and "met" are also words: three letters count only as "pan 40", "pan d".
        if len(word) == 3 and not (after and after[0] == tokens[at + 1]):
            continue
        seen.add(word)
        for i, _ in index.search(" ".join([word, *after]), limit=1):
            yield word, i, rows, after


def _catalogue_facts(text):
    """Catalogue details for medicines named in the text, to ground the answer.
    Returns the facts as text, every medicine found and any clashes between them."""
    text = to_english(text)
    tokens = [t for t in (re.sub(r"^(\d[\d.]*)(?:mg|mcg)$", r"\1", t.strip(".-")) for t in normalize(text).split()) if t]
    facts, seen, found = [], set(), []
    for word, i, rows, after in _named_products(tokens):
        seen.add(word)
        m = _for_check(i)
        if not m["composition"] and m["maybe"]:
            m["contains"] = f"usually {', '.join(m['maybe'])}"
        found.append(m)
        if len(found) <= MAX_DESCRIBED:
            if not after and len({tuple(sorted(index.ingredients[r])) for r in rows if index.ingredients[r]}) > 1:
                facts.append(f"- Several different {word} products exist with different ingredients. Say which one you describe and ask them to check the name on their pack.")
            contains = m.get("contains") or m["composition"] or "not listed"
            if m["missing_ingredients"]:
                contains += " and at least one more ingredient we don't have (say so, and to check the pack)"
            elif m["composition_status"] == "varies":
                contains += " (makers sell different ingredients under this name; tell them to check the pack)"
            facts.append(f"- {m['name']}: contains {contains}; used for {m['uses'] or 'not listed'}; "
                         f"side effects {m['side_effects'] or 'not listed'}" + ("; habit forming" if m["habit_forming"] else ""))
        if len(found) == MAX_CHECKED:
            break
    # Ingredients named on their own count too: "can I take ibuprofen with Ecosprin?"
    for word in dict.fromkeys(tokens):
        plain = interactions.canonical(word)
        if word in seen or plain not in interactions.NAMED or len(found) >= 2 * MAX_CHECKED:
            continue
        # "What is the paracetamol in Dolo?" names one medicine, "Dolo with paracetamol" two.
        if JOINED.search(text) or not any(plain in interactions.contents_of(m) for m in found):
            found.append({"name": word, "composition": word, "generic": True})
    clashes = interactions.check(found)
    advice = {"avoid": "tell them not to combine them without asking a doctor or pharmacist",
              "doctor": "tell them to ask a doctor or pharmacist before combining them",
              "timing": "tell them to take these at different times and ask a pharmacist about the gap"}
    for c in clashes[:8]:
        facts.append(f"- WARNING: {c['medicines'][0]} and {c['medicines'][1]}: {c['text']} The app shows this above your answer, so agree with it without repeating it, and {advice[c['level']]}. "
                     "Never tell them to stop a prescribed medicine.")
    if len(found) > 1:
        facts.append(f"- We checked only these against each other, with a short list of known clashes: {', '.join(m['name'] for m in found)}. "
                     "Never call any of them safe, fine or generally safe with the others. Say so if they named a medicine that isn't in this line.")
    return "\n".join(facts), found, clashes


def _medicine_cards(names):
    """Catalogue entries for medicines the assistant mentioned: confident matches only."""
    cards, seen = [], set()
    for name in names:
        for i, score in index.search(name, limit=1):
            if score >= CONFIDENT_MATCH and i not in seen:
                seen.add(i)
                cards.append(row_payload(i, score))
    return cards


@app.post("/chat")
def chat(request: Request, req: ChatRequest):
    message = req.message.strip()
    if not message:
        return {"reply": ""}
    # Emergency numbers are worked out first, so they show even if the AI can't answer.
    alert = triage.check(message)
    help_card = triage.HELP.get(alert)
    history = [{"role": t.role, "content": t.content[:1500]} for t in req.history[-CHAT_MEMORY:] if t.content.strip()]
    earlier = next((t["content"] for t in reversed(history) if t["role"] == "user"), "")
    facts, found, clashes = _catalogue_facts(f"{message} {req.about.medicines} {earlier}")

    # Warnings go by this question; the one before counts only for "can I take it with milk?".
    meds, problems = found, clashes
    if _catalogue_facts(message)[1]:
        _, meds, problems = _catalogue_facts(f"{message} {req.about.medicines}")
    checked = [m["name"] for m in meds]
    hi = req.lang == "hi" or bool(plain_answer.HINDI.search(message))

    def without_ai(error):
        """What the catalogue alone can say. In an emergency, only the numbers to call."""
        named = [m for m in meds if not m.get("generic")]
        reply = "" if help_card else plain_answer.write(named[:MAX_DESCRIBED], problems, checked, hi=hi)
        if not reply:
            # Hindi letters we couldn't match to a name: ask for the name as printed on the strip.
            return {"reply": "", "error": error, "help": help_card, "type_in_english": bool(plain_answer.HINDI.search(to_english(message)))}
        return {"reply": reply, "from_list": True, "help": None, "follow_ups": [], "medicines": named[:3], "specialist": ""}

    if not security.check_ai_budget(request):
        return without_ai("rate_limited")
    try:
        answer = ai.chat(message, history=history, about=_about_text(req.about),
                         facts=facts,
                         alert=help_card["title"] if help_card else "")
    except ai.AIUnavailable:
        return without_ai("ai_unavailable")
    if not help_card and answer["urgency"] == "emergency":
        help_card = triage.HELP["emergency"]
    # Link only medicines the user named. One the AI brought up could open the wrong
    # product: "hydrocortisone cream" for a rash once linked to an injection.
    asked = set(re.findall(r"\w+", f"{earlier} {message}".lower())) - EVERYDAY_WORDS
    named = [n for n in answer["medicines"] if n.split()[0].lower() in asked]
    # In an emergency, show help only: no products or further browsing.
    return {
        "reply": "\n".join(filter(None, ["" if help_card else plain_answer.mixing(problems, checked, hi), answer["reply"]])),
        "help": help_card,
        "follow_ups": [] if help_card else answer["follow_ups"],
        "medicines": [] if help_card else _medicine_cards(named),
        "specialist": answer["specialist"] if not help_card else "",
    }


# -------------------------------
# FRONTEND
# -------------------------------
# Serve the website from the same port as the API, so the whole app can be
# shared with one link (e.g. a VS Code forwarded port). Registered last so
# the API routes above take priority.
FRONTEND_DIR = os.path.normpath(os.path.join(BASE_DIR, "..", "frontend"))
if os.path.isdir(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
