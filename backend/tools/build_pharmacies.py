"""Build datasets/pharmacies.csv: pharmacies, medicine stores, labs, imaging
centres and blood banks in Delhi NCR, from OpenStreetMap (Overpass API).

Each place gets:
  type       pharmacy | general_store | medical_supply | lab | imaging | blood_bank
  ownership  government | private
  ownership_source  tagged (operator:type) | name (a known government name) | assumed

OpenStreetMap rarely says who runs a shop, so a place is "government" only
when it is tagged so or its name/operator matches a known government scheme
or institution (Jan Aushadhi, Delhi Government Dispensary, CGHS, ESIC, AIIMS,
government hospitals). Everything else is shown as private.

Usage (from the backend folder, venv active):
    python tools/build_pharmacies.py
or, from a CSV exported on overpass-turbo.eu (see docs in the README):
    python tools/build_pharmacies.py --from-csv ../datasets/pharmacies_export.csv
An export covers a rectangle, so each place gets the city of the nearest
Find care place (datasets/places.csv, cities from official boundaries);
places more than 1.5 km from any of them (outside the five cities) are dropped.

Data (c) OpenStreetMap contributors, available under the ODbL.
"""

import csv
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_places import CITIES, address_of, overpass  # noqa: E402

OUT_FILE = os.path.normpath(os.path.join(HERE, "..", "..", "datasets", "pharmacies.csv"))
# Each city's raw download is kept here, so a re-run only fetches missing cities.
CACHE_DIR = os.path.join(HERE, ".overpass_cache")

SELECTORS = [
    '["amenity"="pharmacy"]',
    '["healthcare"="pharmacy"]',
    '["shop"="chemist"]',
    '["shop"="medical_supply"]',
    '["healthcare"="laboratory"]',
    '["healthcare"="sample_collection"]',
    '["healthcare"="blood_donation"]',
    '["healthcare:speciality"~"patholog|radiolog|blood_check|clinical_lab|diagnostic"]',
]
# Name searches are expensive, so they only look at shops and health facilities.
NAME_PATTERN = "jan ?aushadhi|janaushadhi|pmbjp|path ?lab|patholog|diagnostic|imaging|x-?ray|mri|ultrasound|sonograph|scan cent|blood bank"
SELECTORS += [f'["{key}"]["name"~"{NAME_PATTERN}",i]' for key in ("amenity", "healthcare", "shop")]

JAN_AUSHADHI = re.compile(r"jan\s*aushadhi|janaushadhi|pmbjp|pradhan\s*mantri\s*bh?artiya", re.I)
GOVERNMENT = re.compile(
    r"jan\s*aushadhi|janaushadhi|pmbjp|pradhan\s*mantri|\bgovernment\b|\bgovt\b|\bcghs\b|\besic?\b|"
    r"employees.? state insurance|kendriya bhandar|\baiims\b|all india institute|safdarjung|"
    r"ram manohar lohia|\brml hospital|lok nayak|guru tegh bahadur|\bgtb hospital|sucheta kriplani|"
    r"hindu rao|deen dayal upadhyay|lal bahadur shastri hospital|civil hospital|district hospital|"
    r"mohalla clinic|aam aadmi|railway hospital|\bnhm\b", re.I)
GOV_OPERATOR_TYPES = {"government", "public", "state", "national", "municipal", "community"}

CHAINS = [
    ("Dr Lal PathLabs", r"lal\s*path\s*labs?"),
    ("Pathkind Labs", r"pathkind"),
    ("SRL Diagnostics", r"\bsrl\b"),
    ("Thyrocare", r"thyrocare"),
    ("Metropolis", r"metropolis"),
    ("Redcliffe Labs", r"redcliffe"),
    ("Healthians", r"healthians"),
    ("Oncquest", r"oncquest"),
    ("Mahajan Imaging", r"mahajan imaging"),
    ("Apollo Pharmacy", r"apollo\s*pharmacy"),
    ("MedPlus", r"med\s*plus"),
    ("Wellness Forever", r"wellness forever"),
    ("Guardian Pharmacy", r"guardian"),
    ("Frank Ross", r"frank ross"),
    ("Jan Aushadhi Kendra", JAN_AUSHADHI.pattern),
]

LAB_WORDS = re.compile(r"path\s*labs?|patholog|laborator|\blabs?\b|diagnostic|blood test|sample collection", re.I)
IMAGING_WORDS = re.compile(r"imaging|x-?ray|\bmri\b|\bct\b|ct scan|ultrasound|sonograph|scan cent|radiolog", re.I)
FIELDS = ["id", "name", "type", "ownership", "ownership_source", "chain", "jan_aushadhi", "collection_only",
          "speciality", "address", "city", "postcode", "opening_hours", "website", "lat", "lon"]


def city_query(rel_id, minus_id, bbox):
    area = f"area(id:{3600000000 + rel_id})->.city;"
    box = f"({bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]})" if bbox else ""
    body = "".join(f"nwr{s}(area.city){box};" for s in SELECTORS)
    q = f"[out:json][timeout:300];{area}({body})->.all;"
    if minus_id:
        q += f"area(id:{3600000000 + minus_id})->.minus;"
        q += "(" + "".join(f"nwr{s}(area.minus);" for s in SELECTORS) + ")->.inner;(.all; - .inner;)->.all;"
    return q + ".all out center tags;"


def classify(tags):
    """Return the place type, or None if it doesn't belong in this section."""
    name = tags.get("name:en") or tags.get("name") or ""
    text = " ".join([name, tags.get("brand", ""), tags.get("operator", "")])
    amenity, healthcare, shop = tags.get("amenity", ""), tags.get("healthcare", ""), tags.get("shop", "")
    spec = tags.get("healthcare:speciality", "")
    is_hospital = amenity == "hospital" or healthcare == "hospital"

    if JAN_AUSHADHI.search(text):
        return "pharmacy"
    if healthcare == "blood_donation" or re.search(r"blood\s*bank", name, re.I):
        return "blood_bank"
    if healthcare in ("laboratory", "sample_collection"):
        return "imaging" if IMAGING_WORDS.search(name) and not LAB_WORDS.search(name) else "lab"
    if amenity == "pharmacy" or healthcare == "pharmacy":
        return "pharmacy"
    if shop == "chemist":
        return "general_store"
    if shop == "medical_supply":
        return "medical_supply"
    if is_hospital:
        return None  # hospitals are in Find care
    if re.search(r"radiolog", spec) or IMAGING_WORDS.search(name):
        return "imaging"
    if re.search(r"patholog|blood_check|clinical_lab", spec) or LAB_WORDS.search(name):
        return "lab"
    return None


def ownership(tags):
    op_type = tags.get("operator:type", "").lower()
    if op_type in GOV_OPERATOR_TYPES:
        return "government", "tagged"
    if op_type:
        return "private", "tagged"
    text = " ".join([tags.get("name", ""), tags.get("name:en", ""), tags.get("operator", ""), tags.get("brand", "")])
    if GOVERNMENT.search(text):
        return "government", "name"
    return "private", "assumed"


def chain_of(tags):
    text = " ".join([tags.get("name", ""), tags.get("brand", ""), tags.get("operator", "")])
    for label, pattern in CHAINS:
        if re.search(pattern, text, re.I):
            return label
    return ""


def fetch_city(city, rel_id, minus_id, bbox, refresh=False):
    """Download one city, or reuse its saved copy. Returns elements, or None on failure."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, f"{city.lower().replace(' ', '_')}.json")
    if os.path.exists(path) and not refresh:
        print(f"{city}: using saved download", flush=True)
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    print(f"{city}: downloading...", flush=True)
    try:
        elements = overpass(city_query(rel_id, minus_id, bbox)).get("elements", [])
    except RuntimeError as exc:
        print(f"{city}: skipped for now ({exc}). Run the script again later to add it.", flush=True)
        return None
    with open(path, "w", encoding="utf-8") as f:
        json.dump(elements, f)
    time.sleep(5)  # be polite to the free Overpass server
    return elements


def elements_from_export(path):
    """Read an overpass-turbo CSV export and group its places by city."""
    import math
    places_csv = os.path.normpath(os.path.join(HERE, "..", "..", "datasets", "places.csv"))
    with open(places_csv, encoding="utf-8") as f:
        refs = [(float(r["lat"]), float(r["lon"]), r["city"]) for r in csv.DictReader(f)]
    grid = {}
    for lat, lon, city in refs:  # 0.02-degree cells (about 2 km) for fast nearest lookups
        grid.setdefault((int(lat / 0.02), int(lon / 0.02)), []).append((lat, lon, city))

    def city_of(lat, lon):
        best, best_km = None, 1.5
        gy, gx = int(lat / 0.02), int(lon / 0.02)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                for rlat, rlon, city in grid.get((gy + dy, gx + dx), []):
                    km = math.hypot((rlat - lat) * 111, (rlon - lon) * 111 * math.cos(math.radians(lat)))
                    if km < best_km:
                        best, best_km = city, km
        return best

    by_city = {c: [] for c in CITIES}
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            try:
                lat, lon = float(row.get("@lat") or row.get("::lat")), float(row.get("@lon") or row.get("::lon"))
            except (TypeError, ValueError):
                continue
            city = city_of(lat, lon)
            if not city:
                continue
            tags = {k: v for k, v in row.items() if k and not k.startswith(("@", "::")) and v}
            el_type = row.get("@type") or row.get("::type") or "node"
            el_id = row.get("@id") or row.get("::id") or f"{lat},{lon}"
            by_city[city].append({"type": el_type, "id": el_id, "lat": lat, "lon": lon, "tags": tags})
    return by_city


def dedupe(rows, metres=60):
    """OpenStreetMap often maps one shop twice (a point and a building).
    Same name within `metres` = one place; keep the entry with more details."""
    import math
    detail = lambda r: sum(bool(r[k]) for k in ("address", "postcode", "opening_hours", "website", "speciality"))  # noqa: E731
    kept = []
    by_name = {}
    for r in sorted(rows, key=detail, reverse=True):
        key = re.sub(r"[^a-z0-9]", "", r["name"].lower())
        close = False
        for other in by_name.get(key, []):
            dy = (r["lat"] - other["lat"]) * 111_000
            dx = (r["lon"] - other["lon"]) * 111_000 * math.cos(math.radians(r["lat"]))
            if math.hypot(dx, dy) <= metres:
                close = True
                break
        if not close:
            by_name.setdefault(key, []).append(r)
            kept.append(r)
    if len(kept) < len(rows):
        print(f"Merged {len(rows) - len(kept)} duplicate entries")
    return kept


def main():
    refresh = "--refresh" in sys.argv  # re-download every city instead of using saved copies
    export = sys.argv[sys.argv.index("--from-csv") + 1] if "--from-csv" in sys.argv else None
    from_export = elements_from_export(export) if export else None
    rows, seen, missing = [], set(), []
    for city, (rel_id, minus_id, bbox) in CITIES.items():
        if from_export is not None:
            elements = from_export[city]
            print(f"{city}: {len(elements)} places in the export", flush=True)
        else:
            elements = fetch_city(city, rel_id, minus_id, bbox, refresh)
        if elements is None:
            missing.append(city)
            continue
        kept = 0
        for el in elements:
            tags = el.get("tags", {})
            name = (tags.get("name:en") or tags.get("name") or "").strip()
            uid = f"{el['type'][0]}{el['id']}"
            lat = el.get("lat") or el.get("center", {}).get("lat")
            lon = el.get("lon") or el.get("center", {}).get("lon")
            kind = classify(tags)
            if not name or uid in seen or lat is None or lon is None or not kind:
                continue
            seen.add(uid)
            owner, source = ownership(tags)
            rows.append({
                "id": uid,
                "name": name,
                "type": kind,
                "ownership": owner,
                "ownership_source": source,
                "chain": chain_of(tags),
                "jan_aushadhi": "yes" if JAN_AUSHADHI.search(" ".join([name, tags.get("brand", ""), tags.get("operator", "")])) else "",
                "collection_only": "yes" if tags.get("healthcare") == "sample_collection" else "",
                "speciality": tags.get("healthcare:speciality", "").replace(";", ", ").replace("_", " "),
                "address": address_of(tags),
                "city": city,
                "postcode": tags.get("addr:postcode", ""),
                "opening_hours": tags.get("opening_hours", ""),
                "website": tags.get("website") or tags.get("contact:website") or "",
                "lat": round(float(lat), 6),
                "lon": round(float(lon), 6),
            })
            kept += 1
        print(f"  {kept} places", flush=True)

    rows = dedupe(rows)
    rows.sort(key=lambda r: (r["city"], r["type"], r["name"].lower()))
    with open(OUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows):,} places to {OUT_FILE}")
    if missing:
        print(f"Not yet downloaded: {', '.join(missing)}. Run the script again to add them.")


if __name__ == "__main__":
    main()
