"""Correct and complete the ingredients in datasets/medicines.csv.gz.

Source: DATA/updated_indian_medicine_data.csv from
https://github.com/junioralive/Indian-Medicine-Dataset (MIT licence),
about 2.5 lakh medicines. It lists the first two ingredients of every medicine
and the full list for about 3% of them.

What it does, by exact medicine name:
  1. Replaces missing or guessed ingredients with the listed ones.
  2. Uses the full list where there is one (composition_status "full").
  3. Works out a third ingredient (composition_status "worked_out") only when
     the name gives three strengths, and at least two fully listed medicines
     have the same first two ingredients and all the same strengths, and none
     of them disagrees about the third.
  4. Marks names sold with different ingredients by different makers
     (composition_status "varies") and leaves those as they were.

Usage (from the backend folder, venv active):
    python tools/add_full_ingredients.py updated_indian_medicine_data.csv output.csv.gz
"""

import collections
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from services.matcher import COMBINED_STRENGTHS, missing_ingredients  # noqa: E402

CATALOGUE = os.path.join(HERE, "..", "..", "datasets", "medicines.csv.gz")
PART = re.compile(r"([^()+]+?)\s*\(([^)]*)\)")


def key(name):
    return re.sub(r"\s+", " ", str(name).lower()).strip()


def parse(text):
    """'Aceclofenac (100mg) , Paracetamol (325mg)' -> [('Aceclofenac', '100mg'), ...]"""
    parts = []
    # "Vitamin B6 (Pyridoxine) (10mg)": brackets inside a name belong to the name.
    text = re.sub(r"\(([^()]*)\)(?=\s*\()", r"\1", text)
    for name, dose in PART.findall(text):
        name = re.sub(r"\s+", " ", name).strip(" ,")
        if name:
            parts.append((name, re.sub(r"\s+", " ", dose).strip()))
    return parts


def show(parts):
    return ", ".join(f"{name} ({amount})" for name, amount in parts)


def names(parts):
    return {name.lower() for name, _ in parts}


def amount(text):
    """'1gm' -> (1000.0, 'mg'); None when it isn't a plain amount."""
    m = re.fullmatch(r"([\d.]+)(mg|mcg|gm|g|iu|)", re.sub(r"\s", "", text.lower()))
    try:
        return m and (float(m[1]) * (1000 if m[2] in ("g", "gm") else 1), m[2] if m[2] in ("mcg", "iu") else "mg")
    except ValueError:
        return None


def comparable(parts):
    return frozenset((name.lower(), re.sub(r"\s", "", dose.lower())) for name, dose in parts)


def learn_thirds(full_lists):
    evidence = collections.defaultdict(collections.Counter)
    for parts in full_lists:
        if len(parts) != 3:
            continue
        for i, (name, dose) in enumerate(parts):
            if amount(dose):
                evidence[comparable(parts[:i] + parts[i + 1:]), amount(dose)][name, dose] += 1
    return evidence


def third_ingredient(name, parts, evidence):
    combined = max((m.group() for m in COMBINED_STRENGTHS.finditer(name)), key=len, default="")
    left = [amount(x) for x in combined.split("/")]
    if len(parts) != 2 or len(left) != 3 or None in left:
        return None
    for _, dose in parts:
        if amount(dose) not in left:
            return None
        left.remove(amount(dose))
    found = evidence.get((comparable(parts), left[0]))
    if not found or len({n.lower() for n, _ in found}) > 1 or sum(found.values()) < 2:
        return None
    return found.most_common(1)[0][0]


def main(list_file, out_file):
    listed = pd.read_csv(list_file, dtype=str, low_memory=False).fillna("")
    listed["key"] = listed["name"].map(key)
    listed["short"] = [parse(f"{a} {b}") for a, b in zip(listed["short_composition1"], listed["short_composition2"])]
    listed["full"] = [parse(t) for t in listed["salt_composition"]]
    evidence = learn_thirds(listed["full"])

    varies = listed.assign(n=[frozenset(names(p)) for p in listed["short"]]).groupby("key")["n"].nunique()
    varies = set(varies[varies > 1].index)
    # Where a name is repeated, prefer the row with the full list.
    listed = listed.assign(has=listed["full"].map(bool)).sort_values("has", ascending=False, kind="stable")
    by_key = {k: (s, f) for k, s, f in reversed(list(zip(listed["key"], listed["short"], listed["full"])))}

    cat = pd.read_csv(CATALOGUE, dtype=str, low_memory=False).fillna("")
    counts, comps, inferred, statuses = collections.Counter(), [], [], []
    for name, comp, was_inferred in zip(cat["name"], cat["composition"], cat["composition_inferred"]):
        k, status, old = key(name), "", parse(comp)
        short, full = by_key.get(k, ([], []))
        if k in varies:
            status = "varies"
        elif short:
            best = short
            if full and names(short) <= names(full):
                best, status = full, "full"
            elif missing_ingredients(name, show(short)) == 1:
                third = third_ingredient(name, short, evidence)
                if third:
                    best, status = short + [third], "worked_out"
            if not old:
                counts["had none, now listed"] += 1
            elif names(old[:2]) - names(best):
                counts["wrong ingredients corrected"] += 1
            comp, was_inferred = show(best), ""
        counts[f"status {status or 'plain'}"] += 1
        comps.append(comp), inferred.append(was_inferred), statuses.append(status)

    before = sum(1 for n, c in zip(cat["name"], cat["composition"]) if missing_ingredients(n, c))
    cat["composition"], cat["composition_inferred"], cat["composition_status"] = comps, inferred, statuses
    after = sum(1 for n, c, s in zip(cat["name"], comps, statuses) if s != "full" and missing_ingredients(n, c))
    cat.to_csv(out_file, index=False, compression="gzip")
    print(dict(counts))
    print(f"no ingredients: {(cat['composition'] == '').sum():,}; provably incomplete: {before:,} before, {after:,} now")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
