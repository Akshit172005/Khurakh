"""Build datasets/places.csv: hospitals, clinics, doctors, dentists and
pharmacies in Delhi NCR from OpenStreetMap (via the Overpass API).

Each place is assigned to a city using OpenStreetMap's official boundaries,
so it doesn't depend on the often-missing addr:city tag.

Usage (from the backend folder, venv active):
    python tools/build_places.py

Data (c) OpenStreetMap contributors, available under the ODbL.
"""

import csv
import json
import os
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_FILE = os.path.normpath(os.path.join(HERE, "..", "..", "datasets", "places.csv"))
OVERPASS = "https://overpass-api.de/api/interpreter"
AMENITIES = "clinic|hospital|doctors|dentist|pharmacy"

# City -> (OSM boundary relation id, relation to subtract or None, optional bbox s,w,n,e)
CITIES = {
    "Delhi": (1942586, None, None),            # National Capital Territory of Delhi
    "Noida": (18814682, None, None),           # Noida city
    "Greater Noida": (1958053, 18814682,       # Gautam Buddha Nagar district minus Noida,
                      (28.38, 77.40, 28.62, 77.62)),  # limited to the Greater Noida area
    "Ghaziabad": (9999582, None, None),        # Ghaziabad tehsil
    "Gurugram": (10398244, None, None),        # Gurugram tehsil
}

FIELDS = ["id", "name", "category", "speciality", "address", "city", "postcode",
          "phone", "website", "opening_hours", "lat", "lon"]


MIRRORS = [OVERPASS, "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter"]


def overpass(query):
    data = urllib.parse.urlencode({"data": query}).encode()
    for attempt in range(4):
        url = MIRRORS[attempt % len(MIRRORS)]  # the free servers often time out; try mirrors in turn
        req = urllib.request.Request(url, data=data, headers={"User-Agent": "khurakh-student-project"})
        try:
            with urllib.request.urlopen(req, timeout=320) as resp:
                return json.load(resp)
        except Exception as exc:  # rate limit or timeout: wait longer each time
            wait = 15 + 10 * attempt
            print(f"  Overpass error from {url} ({exc}); retrying in {wait} s", flush=True)
            time.sleep(wait)
    raise RuntimeError("Overpass API is not responding; try again later.")


def city_query(rel_id, minus_id, bbox):
    area = f"area(id:{3600000000 + rel_id})->.city;"
    if minus_id:
        area += f"area(id:{3600000000 + minus_id})->.minus;"
    box = f"({bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]})" if bbox else ""
    query = f'[out:json][timeout:180];{area}nwr["amenity"~"^({AMENITIES})$"](area.city){box}'
    if minus_id:
        query += f'->.all;nwr["amenity"~"^({AMENITIES})$"](area.minus)->.inner;(.all; - .inner;);'
    else:
        query += ";"
    return query + "out center tags;"


def phone_of(tags):
    phone = tags.get("phone") or tags.get("contact:phone") or tags.get("contact:mobile") or ""
    return phone.split(";")[0].strip()


def address_of(tags):
    parts = [tags.get("addr:housenumber"), tags.get("addr:street"), tags.get("addr:suburb") or tags.get("addr:place")]
    return ", ".join(p.strip() for p in parts if p and p.strip())


def main():
    rows, seen = [], set()
    for city, (rel_id, minus_id, bbox) in CITIES.items():
        print(f"Fetching {city}...")
        result = overpass(city_query(rel_id, minus_id, bbox))
        count = 0
        for el in result.get("elements", []):
            tags = el.get("tags", {})
            name = (tags.get("name:en") or tags.get("name") or "").strip()
            uid = f"{el['type'][0]}{el['id']}"
            if not name or uid in seen:
                continue
            lat = el.get("lat") or el.get("center", {}).get("lat")
            lon = el.get("lon") or el.get("center", {}).get("lon")
            if lat is None or lon is None:
                continue
            seen.add(uid)
            count += 1
            rows.append({
                "id": uid,
                "name": name,
                "category": tags.get("amenity", ""),
                "speciality": (tags.get("healthcare:speciality") or "").replace(";", ", "),
                "address": address_of(tags),
                "city": city,
                "postcode": tags.get("addr:postcode", ""),
                "phone": phone_of(tags),
                "website": tags.get("website") or tags.get("contact:website") or "",
                "opening_hours": tags.get("opening_hours", ""),
                "lat": round(float(lat), 6),
                "lon": round(float(lon), 6),
            })
        print(f"  {count} named places")
        time.sleep(5)  # be polite to the free Overpass server

    rows.sort(key=lambda r: (r["city"], r["category"], r["name"].lower()))
    with open(OUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows):,} places to {OUT_FILE}")


if __name__ == "__main__":
    main()
