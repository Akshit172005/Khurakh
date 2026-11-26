"""Pharmacy & Labs: pharmacies, medicine stores, labs, imaging centres and
blood banks, from datasets/pharmacies.csv (built by tools/build_pharmacies.py).

Data (c) OpenStreetMap contributors, ODbL.
"""

import csv
import math
import os
import re
from datetime import datetime, timedelta, timezone

TYPES = ["pharmacy", "general_store", "medical_supply", "lab", "imaging", "blood_bank"]
TYPE_ORDER = {t: i for i, t in enumerate(TYPES)}
IST = timezone(timedelta(hours=5, minutes=30))  # India has no daylight saving
DAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
WALK_KMH = 4.5


def _distance_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(a))


# ---------------- opening hours ----------------
def _days(spec):
    """'Mo-Fr,Su' -> {0,1,2,3,4,6}; None if not a day list."""
    out = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            if a not in DAYS or b not in DAYS:
                return None
            i, j = DAYS.index(a), DAYS.index(b)
            out.update(range(i, j + 1) if i <= j else list(range(i, 7)) + list(range(0, j + 1)))
        elif part in DAYS:
            out.add(DAYS.index(part))
        else:
            return None
    return out


def _minutes(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def is_open(hours, now=None):
    """True/False for common OpenStreetMap opening_hours values, None if unknown.

    Handles "24/7", "Mo-Sa 09:00-21:00; Su off", "Mo-Su 09:00-13:00,17:00-21:00",
    rules with no days ("10:00-22:00") and spans past midnight ("20:00-02:00").
    """
    hours = (hours or "").strip()
    if not hours:
        return None
    if hours == "24/7":
        return True
    now = now or datetime.now(IST)
    today, minute = now.weekday(), now.hour * 60 + now.minute
    yesterday = (today - 1) % 7

    schedule = {}  # day -> list of (start, end); later rules override earlier ones
    for rule in hours.split(";"):
        rule = rule.strip()
        if not rule:
            continue
        m = re.fullmatch(r"(?:([A-Za-z,\- ]+?)\s+)?(off|closed|24:00|[\d:,\-\s]+)", rule)
        if not m:
            return None
        day_spec, times = m.group(1), m.group(2).strip()
        days = _days(day_spec.replace(" ", "")) if day_spec else set(range(7))
        if days is None:
            return None
        if times in ("off", "closed"):
            spans = []
        elif times == "24:00":
            spans = [(0, 1440)]
        else:
            spans = []
            for span in times.split(","):
                parts = span.strip().split("-")
                if len(parts) != 2 or not all(re.fullmatch(r"\d{1,2}:\d{2}", p) for p in parts):
                    return None
                spans.append((_minutes(parts[0]), _minutes(parts[1])))
        for d in days:
            schedule[d] = spans

    for start, end in schedule.get(today, []):
        if start <= end and start <= minute < end:
            return True
        if start > end and minute >= start:  # opened today, closes after midnight
            return True
    for start, end in schedule.get(yesterday, []):
        if start > end and minute < end:  # opened yesterday, still open after midnight
            return True
    return False


# ---------------- the store list ----------------
class Stores:
    def __init__(self, path):
        self.items = []
        if not os.path.exists(path):
            print(f"No pharmacies file at {path}; run tools/build_pharmacies.py.")
            return
        with open(path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                row["lat"], row["lon"] = float(row["lat"]), float(row["lon"])
                row["_search"] = " ".join([row["name"], row["chain"], row["speciality"], row["address"], row["postcode"]]).lower()
                self.items.append(row)
        print(f"Loaded {len(self.items):,} pharmacies, stores and labs")

    def cities(self):
        out = {}
        for p in self.items:
            c = out.setdefault(p["city"], {"name": p["city"], "count": 0, "government": 0, "types": {}})
            c["count"] += 1
            c["government"] += p["ownership"] == "government"
            c["types"][p["type"]] = c["types"].get(p["type"], 0) + 1
        return sorted(out.values(), key=lambda c: -c["count"])

    def search(self, city=None, types=None, ownership=None, q=None, lat=None, lon=None,
               radius_km=None, open_now=False, limit=100):
        near = lat is not None and lon is not None
        now = datetime.now(IST)
        pool = []
        for p in self.items:
            if not near and city and p["city"].lower() != city.lower():
                continue
            if q and not all(w in p["_search"] for w in q.lower().split()):
                continue
            dist = _distance_km(lat, lon, p["lat"], p["lon"]) if near else None
            if near and radius_km and dist > radius_km:
                continue
            open_state = is_open(p["opening_hours"], now)
            if open_now and open_state is not True:
                continue
            pool.append((dist, open_state, p))

        # Counts for the filter chips are taken before the type/ownership filters,
        # so the chips show what each choice would give.
        counts = {t: 0 for t in TYPES}
        owners = {"government": 0, "private": 0}
        for _, _, p in pool:
            counts[p["type"]] = counts.get(p["type"], 0) + 1
            owners[p["ownership"]] = owners.get(p["ownership"], 0) + 1

        results = [(d, o, p) for d, o, p in pool
                   if (not types or p["type"] in types) and (not ownership or p["ownership"] == ownership)]
        if near:
            results.sort(key=lambda t: t[0])
        else:
            # Without a location: pharmacies first, then stores, labs...; within a type,
            # places open now, then government ones, then by name.
            results.sort(key=lambda t: (TYPE_ORDER.get(t[2]["type"], 9), t[1] is not True,
                                        t[2]["ownership"] != "government", t[2]["name"].lower()))

        out = []
        for dist, open_state, p in results[:limit]:
            item = {k: v for k, v in p.items() if not k.startswith("_")}
            item["distance_km"] = round(dist, 2) if dist is not None else None
            item["walk_min"] = round(dist / WALK_KMH * 60) if dist is not None else None
            item["open_now"] = open_state
            item["open_24x7"] = p["opening_hours"].strip() == "24/7"
            out.append(item)
        return {"total": len(results), "counts": counts, "ownership_counts": owners, "results": out}
