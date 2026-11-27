"""Khurakh API: medicine search, strip scanning (OCR), categories and chat."""

import asyncio
import math
import os
import re
import tempfile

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
from services.matcher import MedicineIndex, parse_ingredients  # noqa: E402
try:  # Server-side OCR is optional: EasyOCR needs about 1 GB of memory.
    from services.ocr_service import read_lines  # noqa: E402
except ImportError:
    read_lines = None
from services.places import Places  # noqa: E402
from services import security  # noqa: E402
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


def _identify(request, lines):
    """Shared by /upload (server OCR) and /identify (browser OCR)."""
    read_text = " | ".join(lines)
    if not lines:
        return {"source": "not_found", "message": "No text could be read from the photo.", "read_text": ""}

    found = index.identify(lines)
    if found["row"] is not None:
        medicine = row_payload(found["row"])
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
                         limit=max(1, min(limit, 200)))


# -------------------------------
# CHAT
# -------------------------------
class ChatRequest(BaseModel):
    message: str = Field(max_length=2000)


@app.post("/chat")
def chat(request: Request, req: ChatRequest):
    message = req.message.strip()
    if not message:
        return {"reply": ""}
    if not security.check_ai_budget(request):
        return {"reply": "", "error": "rate_limited"}
    try:
        return {"reply": ai.chat(message)}
    except ai.AIUnavailable:
        return {"reply": "", "error": "ai_unavailable"}


# -------------------------------
# FRONTEND
# -------------------------------
# Serve the website from the same port as the API, so the whole app can be
# shared with one link (e.g. a VS Code forwarded port). Registered last so
# the API routes above take priority.
FRONTEND_DIR = os.path.normpath(os.path.join(BASE_DIR, "..", "frontend"))
if os.path.isdir(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
