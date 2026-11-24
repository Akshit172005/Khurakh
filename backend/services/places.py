"""Hospitals, clinics, doctors, dentists and pharmacies near the user.

Data comes from datasets/places.csv (built by tools/build_places.py from
OpenStreetMap). Data (c) OpenStreetMap contributors, ODbL.
"""

import csv
import math
import os

CATEGORY_ORDER = {"hospital": 0, "clinic": 1, "doctors": 2, "dentist": 3, "pharmacy": 4}


def _distance_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


class Places:
    def __init__(self, path):
        self.items = []
        if not os.path.exists(path):
            print(f"No places file at {path}; 'Find care' will be empty. Run tools/build_places.py.")
            return
        with open(path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                row["lat"] = float(row["lat"])
                row["lon"] = float(row["lon"])
                row["_search"] = f"{row['name']} {row['speciality']} {row['address']}".lower()
                self.items.append(row)
        print(f"Loaded {len(self.items):,} health places")

    def cities(self):
        out = {}
        for p in self.items:
            c = out.setdefault(p["city"], {"name": p["city"], "count": 0, "lat": 0.0, "lon": 0.0, "categories": {}})
            c["count"] += 1
            c["lat"] += p["lat"]
            c["lon"] += p["lon"]
            c["categories"][p["category"]] = c["categories"].get(p["category"], 0) + 1
        for c in out.values():
            c["lat"] = round(c["lat"] / c["count"], 5)
            c["lon"] = round(c["lon"] / c["count"], 5)
        return sorted(out.values(), key=lambda c: -c["count"])

    def search(self, city=None, category=None, q=None, lat=None, lon=None, speciality=None, limit=50):
        results = self.items
        if city:
            results = [p for p in results if p["city"].lower() == city.lower()]
        if category:
            results = [p for p in results if p["category"] == category]
        if speciality:
            s = speciality.lower()
            results = [p for p in results if s in p["speciality"].lower()]
        if q:
            words = q.lower().split()
            results = [p for p in results if all(w in p["_search"] for w in words)]

        if lat is not None and lon is not None:
            scored = [(_distance_km(lat, lon, p["lat"], p["lon"]), p) for p in results]
            scored.sort(key=lambda t: t[0])
        else:
            scored = [(None, p) for p in results]
            # Without a location: hospitals first, then places with a phone, then by name.
            scored.sort(key=lambda t: (CATEGORY_ORDER.get(t[1]["category"], 9), t[1]["phone"] == "", t[1]["name"].lower()))

        total = len(scored)
        out = []
        for dist, p in scored[:limit]:
            item = {k: v for k, v in p.items() if not k.startswith("_")}
            item["distance_km"] = round(dist, 1) if dist is not None else None
            out.append(item)
        return {"total": total, "results": out}
