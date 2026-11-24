"""Khurakh API: medicine search, strip scanning (OCR), categories and chat."""

import os
import re
import tempfile

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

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
from services.ocr_service import read_lines  # noqa: E402
from services.places import Places  # noqa: E402

# -------------------------------
# APP
# -------------------------------
app = FastAPI(title="Khurakh API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------
# DATA
# -------------------------------
DATASET_FILE = os.environ.get("DATASET_FILE") or os.path.join("..", "datasets", "medicines.csv.gz")
DATASET_PATH = DATASET_FILE if os.path.isabs(DATASET_FILE) else os.path.normpath(os.path.join(BASE_DIR, DATASET_FILE))

df = load_dataset(DATASET_PATH)
index = MedicineIndex(df)
class_key = df["therapeutic_class"].str.strip().str.lower()
places = Places(os.path.normpath(os.path.join(BASE_DIR, "..", "datasets", "places.csv")))

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
EMPTY = {"", "nan", "n/a", "na", "none", "not available"}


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


def ai_payload(medicine):
    return {
        "name": medicine["name"],
        "price": "",
        "composition": medicine.get("composition", ""),
        "uses": medicine.get("uses", ""),
        "side_effects": medicine.get("side_effects", ""),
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
    return {"status": "ok", "medicines": len(df), "ai_model": ai.MODEL}


# -------------------------------
# SEARCH
# -------------------------------
@app.get("/search")
def search(query: str):
    query = query.strip()
    if len(query) < 2:
        return {"results": []}

    matches = index.search(query, limit=10)
    if matches:
        return {"results": [row_payload(i, score) for i, score in matches]}

    # Not in the catalogue: ask the AI, which first checks it's a real medicine.
    try:
        medicine = ai.lookup(query)
    except ai.AIUnavailable:
        return {"results": [], "ai_unavailable": True}
    return {"results": [ai_payload(medicine)] if medicine else []}


# -------------------------------
# SCAN (OCR)
# -------------------------------
@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    if file.content_type and not file.content_type.startswith("image/"):
        return {"source": "error", "message": "Please upload an image file (JPG or PNG)."}

    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        return {"source": "error", "message": "That image is too large. Please use one under 10 MB."}

    suffix = os.path.splitext(file.filename or "")[1].lower()
    if not re.fullmatch(r"\.[a-z0-9]{1,5}", suffix):
        suffix = ".jpg"
    # Random temp name: never trust the uploaded filename for paths.
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(data)
        temp_path = tmp.name
    try:
        lines = [text for text, _ in read_lines(temp_path)]
    finally:
        os.remove(temp_path)

    read_text = " | ".join(lines)
    if not lines:
        return {"source": "not_found", "message": "No text could be read from the photo.", "read_text": ""}

    found = index.identify(lines)
    if found["row"] is not None:
        medicine = row_payload(found["row"])
        return {"source": "database", "medicine": medicine, "confidence": found["confidence"], "read_text": read_text}

    if found["brand_word"]:
        try:
            medicine = ai.lookup(found["brand_word"], ocr_text=read_text)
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
    rows = df.index[class_key == name.strip().lower()]
    # Show medicines still on sale with a listed price first.
    ranked = sorted(rows, key=lambda i: (
        index.discontinued[i],
        df.at[i, "price"] == "",
        len(df.at[i, "name"]),
    ))[: max(1, min(limit, 100))]
    return {"results": [row_payload(i) for i in ranked]}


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
    return places.search(city=city or None, category=category or None, q=q.strip() or None,
                         speciality=speciality.strip() or None, lat=lat, lon=lon,
                         limit=max(1, min(limit, 200)))


# -------------------------------
# CHAT
# -------------------------------
class ChatRequest(BaseModel):
    message: str


@app.post("/chat")
def chat(req: ChatRequest):
    message = req.message.strip()[:2000]
    if not message:
        return {"reply": ""}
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
