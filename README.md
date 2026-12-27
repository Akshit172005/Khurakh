# 💊 Khurakh – AI-Powered Medicine Scanner & Medical Assistant

<p align="center">

![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi)
![Tesseract.js](https://img.shields.io/badge/Tesseract.js-OCR%20in%20browser-orange?style=for-the-badge)
![Groq](https://img.shields.io/badge/Groq-gpt--oss--120b-green?style=for-the-badge)
![Medicines](https://img.shields.io/badge/Medicines-2.2%20lakh-teal?style=for-the-badge)

</p>

---

## 📖 About

**Khurakh** is an AI-powered healthcare web app that helps people understand their medicines and find care nearby, using **Computer Vision, OCR, AI and full-stack development**.

Search by name or scan a medicine strip, and Khurakh shows:

- 💊 Medicine name
- 🧪 Composition (active ingredients)
- ✅ Uses
- ⚠️ Side effects and habit-forming warnings
- 💰 Price (where available)
- 🔄 Alternative medicines with the same ingredients

The catalogue covers **2,22,832 medicines**. When a medicine isn't in it, an AI model (**Groq, `openai/gpt-oss-120b`**) writes a clearly labelled summary, after first checking that the input is a real medicine.

**Find care** lists **2,345 hospitals, clinics, doctors, dentists and pharmacies** in Delhi, Noida, Greater Noida, Ghaziabad and Gurugram, on a map, sorted by distance.

---

# 🚀 Key Features

### 🔍 Smart Medicine Search

- Brand names, with typos: `combiflem` → Combiflam
- Brand + strength picks the right variant: `dolo 650` → Dolo 650 Tablet
- Ingredient (generic) search: `pantoprazole` lists medicines that contain it
- Searches the full catalogue in about 3 ms

### 📸 Medicine Strip Scanner

- Upload a photo, drag and drop, or use the camera
- Optional crop around the medicine name
- The photo is read **on the user's device** with Tesseract.js and never uploaded; only the text lines go to the server
- The matcher ignores packaging words, salt names and manufacturer names, tries every brand on the strip in turn, and only accepts a product whose ingredients match the strip
- Uses the strength printed on the strip to pick the right variant

### 🤖 AI Fallback (clearly labelled)

If a medicine isn't in the catalogue:

- The AI first confirms it's a real medicine, so text like "pain relief" never becomes a fake medicine page
- Returns uses, side effects, precautions and composition
- Suggests catalogue alternatives with the same ingredient
- Results are cached in `datasets/ai_learned.json` and never written into the catalogue

### 💬 AI Medicine Assistant

Ask questions in plain language, with suggested questions to start:

- What is Crocin used for?
- Can I take Paracetamol after food?
- What are the side effects of antibiotics?

### 📋 My Medicines

- Save the medicines you take; the list stays in your browser and opens without internet
- Known clashes are found by a fixed list with a source for each rule (`backend/services/interactions.py`), not by AI
- "Nothing found" is never shown as "safe", and medicines we can't check fully are named
- The same fixed warnings are placed above AI answers, so the AI's wording can't hide a clash
- The rules cover well-known clashes only and have not yet been reviewed by a pharmacist

### 🇮🇳 Hindi, 📱 Installable

- The whole site switches between English and Hindi (`frontend/i18n.js`)
- Can be installed on a phone; saved medicines open offline
- When the AI is at its limit, a backup model answers, then the medicine list itself

### ✅ Safety tests

`cd backend && python -m unittest discover tests -v` (also run by GitHub on every push)

### ⚖️ Compare & 🗂️ Browse

- Compare up to 4 medicines side by side; the lowest price is highlighted
- Browse 22 categories (pain & fever, heart, diabetes, skin…)

### 🏥 Find Care Near You

- City chips with live counts and **"Use my location"** (sorted by distance)
- Filter by hospitals, clinics, doctors, dentists and pharmacies, or search by name
- Map with colour-coded pins and **Directions** links
- Specialist search via Google Maps (cardiologist, dermatologist, paediatrician…)
- Each medicine page links to the right specialist, e.g. heart medicines → "Find a cardiologist near you"

### 💊 Pharmacy & Labs

- Pharmacies, general medicine stores, medical supply shops, diagnostic labs, imaging and scan centres, and blood banks in the same five cities
- **Government and private shown differently**: a green "Government" badge and square map pins for government places (Jan Aushadhi Kendras, Delhi Government Dispensaries, CGHS, ESIC, government hospital blood banks); private places use round pins
- Combine type filters, with live counts on each one; filter by Government or Private
- **Open now**, from each place's opening hours (read in Indian time, including hours past midnight); 24×7 places marked
- With your location: a 1, 2, 5 or 10 km radius, nearest first, with walking time
- Chain badges (Dr Lal PathLabs, Pathkind, Apollo Pharmacy…), and sample-collection-only centres marked
- "Find a pharmacy near you" on every medicine page

### 🛡️ Safety

- Habit-forming medicines show a warning
- AI-written content is always labelled
- Compositions inferred from substitutes are marked "check the strip"

---

# 📊 Accuracy

Measured by `backend/tests/evaluate.py` on the full catalogue ([full report](backend/tests/accuracy_report.md)). "Old" is the matching logic before the backend rewrite, run on the same data.

| Test | Old | New |
|---|---|---|
| Search: correct top result (41 queries) | 56% | **95%** |
| Scan: correct brand identified (18 strips) | 0% | **100%** |
| Search time per query | 2.5 s | **4 ms** |

The scan test uses generated strip images with clean text. Real photos with glare and curved foil will score lower.

---

# 🧠 How It Works

```text
            Medicine name  ─────────┐        Strip photo
                                    │             │
                                    │             ▼
                                    │  Tesseract.js (in browser)
                                    │             │
                                    ▼             ▼
                     Matcher: brand · strength · ingredient · typo
                                    │
                     ┌──────────────┴──────────────┐
                     ▼                             ▼
               Found in catalogue          Not in catalogue
               (2.2 lakh medicines)                │
                     │                             ▼
                     │                  AI: is it a real medicine?
                     │                    │                 │
                     │                   yes                no
                     │                    ▼                 ▼
                     │              AI summary          "No results"
                     │           + catalogue alternatives
                     └──────────────┬──────────────┘
                                    ▼
             Medicine page → Compare · Ask AI · Find a specialist nearby
```

---

# 🛠️ Tech Stack

| Area | Technologies |
|---|---|
| Backend | Python 3.12, FastAPI, Uvicorn |
| Frontend | HTML5, CSS3, vanilla JavaScript, Cropper.js, Leaflet |
| AI / ML | Tesseract.js in the browser (optional EasyOCR on the server), Groq API (`openai/gpt-oss-120b`) |
| Matching | Custom index: exact, prefix, ingredient and fuzzy (difflib) lookup tables |
| Data | Pandas, NumPy, OpenStreetMap (Overpass API) |

---

# 📂 Project Structure

```text
Khurakh
├── backend
│   ├── api.py                 # FastAPI app: API endpoints + serves the frontend
│   ├── .env.example           # copy to .env and add your Groq key
│   ├── services
│   │   ├── matcher.py         # medicine search and strip identification
│   │   ├── dataset.py         # loads the catalogue, maps column names
│   │   ├── ocr_service.py     # optional server-side EasyOCR (requirements-ocr.txt)
│   │   ├── ai.py              # Groq: medicine lookup and chat
│   │   ├── places.py          # Find care: search and distance sorting
│   │   ├── stores.py          # Pharmacy & Labs: filters, distance, open now
│   │   └── security.py        # rate limits, upload checks, security headers
│   ├── tools
│   │   ├── build_dataset.py   # builds datasets/medicines.csv.gz
│   │   └── build_places.py    # builds datasets/places.csv from OpenStreetMap
│   └── tests
│       ├── test_cases.py      # search and scan test cases
│       ├── evaluate.py        # accuracy test: old vs new
│       └── accuracy_report.md
├── datasets
│   ├── medicines.csv.gz       # medicine catalogue (2,22,832 medicines)
│   ├── places.csv             # hospitals, clinics, pharmacies (2,345 places)
│   ├── pharmacies.csv         # pharmacies, medicine stores, labs, blood banks
│   └── FINAL_DATASET.csv      # original catalogue (source for composition and price)
├── frontend
│   ├── index.html
│   ├── style.css
│   └── script.js
├── requirements.txt
└── README.md
```

---

# 📷 Screenshots

## 🏠 Home Page

<img width="1918" height="931" alt="image" src="https://github.com/user-attachments/assets/996e1585-80f7-4f3f-8cea-39f1c3899901" />

---

## 🔍 Medicine Search

<img width="1918" height="932" alt="image" src="https://github.com/user-attachments/assets/468fbd9b-7f62-4ba8-a6e0-1767830d8d97" />

---

## 📸 OCR Scanner

<img width="1918" height="927" alt="image" src="https://github.com/user-attachments/assets/88a4b918-ccaf-449a-ac38-b8637f8b3112" />

---

## 💬 AI Chatbot

<img width="1918" height="927" alt="image" src="https://github.com/user-attachments/assets/ca779ba3-405b-4d6f-8cac-251ae30f0ca2" />
<img width="1912" height="693" alt="image" src="https://github.com/user-attachments/assets/cff6e93d-b038-4859-b301-ab04392f8450" />

---

# ⚙️ Installation

You need **Python 3.12** (3.11–3.12 are tested; the optional server scanner needs PyTorch, which has no build for newer versions yet).

## 1️⃣ Clone the repository

```bash
git clone https://github.com/Akshit172005/Khurakh.git
cd Khurakh
```

## 2️⃣ Create and activate a virtual environment

### Windows (PowerShell)

```powershell
py -3.12 -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### Linux / macOS

```bash
python3.12 -m venv venv
source venv/bin/activate
```

## 3️⃣ Install dependencies

```bash
pip install -r requirements.txt
```

That's all the website needs (about 170 MB): strip photos are read in the browser with Tesseract.js.

Optional: `pip install -r requirements-ocr.txt` adds the server-side scanner (EasyOCR and PyTorch, about 1 GB). It's only needed for the `/upload` endpoint and the accuracy test (`backend/tests/evaluate.py`).

## 4️⃣ Add your Groq API key

Copy the example settings file:

```bash
# Windows
copy backend\.env.example backend\.env
# Linux / macOS
cp backend/.env.example backend/.env
```

Then open `backend/.env` and replace `your_groq_key_here` with a free key from [console.groq.com/keys](https://console.groq.com/keys).

`backend/.env` is git-ignored, so your key is never committed. Search, scan and Find care work without a key; only the AI features need it.

## 5️⃣ Start the app

```bash
cd backend
python -m uvicorn api:app --reload
```

Wait for `Application startup complete` (a few seconds while it loads 2.2 lakh medicines), then open:

```
http://127.0.0.1:8000
```

The backend serves both the website and the API, so there's no separate frontend server. The first scan downloads the in-browser text reader (a few MB), so it's slower than later scans.

---

# 🌐 Deploying (free)

Khurakh is set up for **Render**: free, no credit card, no server to manage, and it redeploys on every push to `main`. The whole setup is in `render.yaml`; follow [deploy/render/README.md](deploy/render/README.md) (about 10 minutes). The free plan sleeps after about 15 minutes without visitors, so the first visit after that takes about a minute.
---

# 🔗 Sharing With a Friend (No Deployment)

1. Keep the backend running.
2. In VS Code, open the **Ports** tab → **Forward a Port** → `8000` (sign in with GitHub when asked).
3. Right-click the port → **Port Visibility** → **Public**.
4. Right-click → **Copy Local Address** and send the link.

The link only works while your computer and the backend are running. Everyone using it uses your Groq key, so stop forwarding when you're done.

---

# 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Status, number of medicines, AI model |
| GET | `/search?query=dolo 650` | Search by brand, strength, ingredient or typo; AI fallback if not found |
| POST | `/identify` | Identify a medicine from text read off a strip: `{"lines": ["Paracetamol Tablets IP 650 mg", "Genericart"]}` (used by the website) |
| POST | `/upload` | Scan a strip photo on the server (multipart field `file`, image up to 10 MB). Only where `requirements-ocr.txt` is installed |
| GET | `/classes` | Medicine categories with counts |
| GET | `/class?name=CARDIAC` | Medicines in a category |
| GET | `/cities` | Cities available in Find care, with counts |
| GET | `/places?city=Noida&category=hospital` | Places, filtered by `city`, `category`, `speciality` and `q`; pass `lat` and `lon` to sort by distance |
| GET | `/stores/cities` | Cities in Pharmacy & Labs, with counts by type and how many are government |
| GET | `/stores?city=Delhi&types=pharmacy,lab&ownership=government&open_now=true` | Pharmacies, stores and labs. `types`: pharmacy, general_store, medical_supply, lab, imaging, blood_bank; `ownership`: government or private; `lat`, `lon` and `radius_km` (0.5–50) for nearby places |
| POST | `/chat` | Ask the assistant: `{"message": "What is Crocin used for?"}` |

Interactive API docs: `http://127.0.0.1:8000/docs`

---

# 🗃️ Data

| Dataset | Source | Notes |
|---|---|---|
| `medicines.csv.gz` | [All India Drug Bank](https://www.kaggle.com/datasets/ankushpoddar/all-india-drug-bank-database) (Kaggle) + `FINAL_DATASET.csv` | 2,22,832 medicines with uses, side effects, substitutes and categories. Composition for 61.6% (most of it inferred from substitutes, which share ingredients). Price for about 6,000. |
| `places.csv` | [OpenStreetMap](https://www.openstreetmap.org/copyright) via the Overpass API | 2,345 named places. Cities assigned using OpenStreetMap boundaries. © OpenStreetMap contributors, ODbL. |
| `pharmacies.csv` | [OpenStreetMap](https://www.openstreetmap.org/copyright) via the Overpass API | Places tagged `amenity`/`healthcare=pharmacy`, `shop=chemist`, `shop=medical_supply`, `healthcare=laboratory`, [`healthcare=sample_collection`](https://wiki.openstreetmap.org/wiki/Tag:healthcare=laboratory), `healthcare=blood_donation`, plus labs and scan centres found by speciality or name. A place is "government" only if tagged `operator:type=government` or its name matches a known government scheme; others are shown as private. The official Jan Aushadhi register ([janaushadhi.gov.in](http://www.janaushadhi.gov.in)) has no map positions, so few kendras appear yet. |

Map tiles © Esri. AI responses by Groq.

### Rebuild the data (optional)

From the `backend` folder, with the venv active:

```bash
# Medicine catalogue: pass the CSV downloaded from the Kaggle dataset above
python tools/build_dataset.py "path/to/all_medicine databased.csv"

# Places: fetches fresh data from OpenStreetMap
python tools/build_places.py

# Pharmacies, stores and labs (recommended): export the rectangle query from
# overpass-turbo.eu as CSV to datasets/pharmacies_export.csv, then:
python tools/build_pharmacies.py --from-csv ../datasets/pharmacies_export.csv
# or download city by city (slow when the free Overpass servers are busy;
# finished cities are saved, so re-running only fetches the missing ones):
python tools/build_pharmacies.py
```

### Run the accuracy test

```bash
python tests/evaluate.py
```

---

# ⚠️ Known Limitations

- About 38% of medicines have no composition, so an ingredient search won't list them.
- Most compositions are inferred from substitutes, not listed directly. The app tells users to check the strip.
- Prices are known for only about 6,000 medicines.
- Not every place in Find care has full details, and individual doctors are sparsely listed. Specialists link out to Google Maps instead.
- Scan accuracy on real photos (glare, curved foil, blur) hasn't been measured yet.

---

# 🚀 Future Improvements

- 📊 Measure scan accuracy on real strip photos
- 🗄️ PostgreSQL for user data (accounts, saved medicines, scan history)
- 💰 Prices and verified compositions for the full catalogue
- 🌆 More cities in Find care
- 📦 Barcode scanner
- 📑 Prescription scanner
- 🎙 Voice search
- 🌍 Multi-language support (Hindi first)
- 📱 Mobile app

---

# 👨‍💻 Author

## Akshit Gupta

**B.Tech Computer Science (Data Science)**

Bennett University

### GitHub

https://github.com/Akshit172005

### LinkedIn

_Add your LinkedIn profile here_

---

# ⭐ Support

If you found this project useful, consider giving it a **⭐ Star** on GitHub!

It helps others discover the project and motivates further development.

---

## ⚠️ Disclaimer

Khurakh is developed for **educational and informational purposes only**.

The information provided by the application, including AI-generated summaries, should **not** be considered professional medical advice. Always consult a qualified doctor or pharmacist before taking, stopping or changing any medication. In an emergency, call **112**.
