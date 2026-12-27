"""Khurakh API: medicine search, strip scanning (OCR), categories and chat."""

import asyncio
import math
import os
import re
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
from services.matcher import MedicineIndex, missing_ingredients, normalize, parse_ingredients  # noqa: E402
try:  # Server-side OCR is optional: EasyOCR needs about 1 GB of memory.
    from services.ocr_service import read_lines  # noqa: E402
except ImportError:
    read_lines = None
from services.places import Places  # noqa: E402
from services.everyday_words import EVERYDAY_WORDS  # noqa: E402
from services import security, triage  # noqa: E402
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

API_PATHS = ("/search", "/upload", "/identify", "/chat", "/classes", "/class", "/cities", "/places", "/stores", "/health")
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
        "precautions": "Consult your doctor for detailed precautions.",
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


@app.get("/class")
def medicines_by_class(name: str, limit: int = 24):
    rows = df.index[class_key == _short(name).lower()]
    # Show medicines still on sale with a listed price first.
    ranked = sorted(rows, key=lambda i: (
        index.discontinued[i],
        df.at[i, "price"] == "",
        len(df.at[i, "name"]),
    ))[: max(1, min(limit, 100))]
    return {"results": [row_payload(i) for i in ranked]}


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


def _catalogue_facts(text):
    """Catalogue details for brands named in the text, to ground the answer."""
    tokens = [re.sub(r"^(\d[\d.]*)(?:mg|mcg)$", r"\1", t.strip(".-")) for t in normalize(text).split()]
    facts, seen, contents = [], set(), {}
    for at, word in enumerate(tokens):
        if len(word) < 4 or word in EVERYDAY_WORDS or word in seen or word not in index.by_base:
            continue
        seen.add(word)
        # "Wellgesic SP" and "Wellgesic TH" differ: keep the variant and strength written next to the brand.
        rows = index.by_base[word]
        after = [t for t in tokens[at + 1:at + 4] if any(t in index.name_n[i].split()[1:] or
                 (t[0:1].isdigit() and re.search(rf"\b{re.escape(t)}(?:mg|mcg)?\b", index.name_n[i])) for i in rows)]
        for i, _ in index.search(" ".join([word, *after]), limit=1):
            m = row_payload(i)
            contents[m["name"]] = set(parse_ingredients(m["composition"]))
            if not m["composition"]:
                # e.g. plain "Crocin": go by what most products of the brand contain.
                listed = [set(index.ingredients[r]) for r in rows if index.ingredients[r]]
                usual = {ing for one in listed for ing in one if sum(ing in other for other in listed) * 2 > len(listed)}
                contents[m["name"]] = usual
                m["composition"] = f"usually {', '.join(sorted(usual))}" if usual else ""
            if not after and len({tuple(sorted(index.ingredients[r])) for r in rows if index.ingredients[r]}) > 1:
                facts.append(f"- Several different {word} products exist with different ingredients. Say which one you describe and ask them to check the name on their pack.")
            contains = m["composition"] or "not listed"
            if m["missing_ingredients"]:
                contains += " and at least one more ingredient we don't have (say so, and to check the pack)"
            elif m["composition_status"] == "varies":
                contains += " (makers sell different ingredients under this name; tell them to check the pack)"
            facts.append(f"- {m['name']}: contains {contains}; used for {m['uses'] or 'not listed'}; "
                         f"side effects {m['side_effects'] or 'not listed'}" + ("; habit forming" if m["habit_forming"] else ""))
        if len(contents) == 3:
            break
    names = list(contents)
    for n, first in enumerate(names):
        for second in names[n + 1:]:
            for shared in sorted(contents[first] & contents[second]):
                facts.append(f"- WARNING: {first} and {second} BOTH contain {shared}. Taking both risks an overdose. "
                             "Start your answer with this and tell them not to combine them without asking a doctor or pharmacist.")
    return "\n".join(facts)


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
    if not security.check_ai_budget(request):
        return {"reply": "", "error": "rate_limited", "help": help_card}
    history = [{"role": t.role, "content": t.content[:1500]} for t in req.history[-CHAT_MEMORY:] if t.content.strip()]
    earlier = next((t["content"] for t in reversed(history) if t["role"] == "user"), "")
    try:
        answer = ai.chat(message, history=history, about=_about_text(req.about),
                         facts=_catalogue_facts(f"{message} {req.about.medicines} {earlier}"),
                         alert=help_card["title"] if help_card else "")
    except ai.AIUnavailable:
        return {"reply": "", "error": "ai_unavailable", "help": help_card}
    if not help_card and answer["urgency"] == "emergency":
        help_card = triage.HELP["emergency"]
    # Link only medicines the user named. One the AI brought up could open the wrong
    # product: "hydrocortisone cream" for a rash once linked to an injection.
    asked = set(re.findall(r"\w+", f"{earlier} {message}".lower())) - EVERYDAY_WORDS
    named = [n for n in answer["medicines"] if n.split()[0].lower() in asked]
    # In an emergency, show help only: no products or further browsing.
    return {
        "reply": answer["reply"],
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
