"""Build datasets/medicines.csv.gz, the catalogue Khurakh searches.

Sources:
  1. All India Drug Bank (Kaggle: ankushpoddar/all-india-drug-bank-database),
     about 2.48 lakh medicines with uses, side effects, substitutes and classes.
     It has no composition, price or manufacturer.
  2. datasets/FINAL_DATASET.csv, about 6,000 medicines that do have
     composition, price and manufacturer.

Composition for the rest is inferred: substitutes share the same active
ingredients, so a known composition is copied to a medicine's substitutes,
then to theirs, until nothing changes. Inferred rows are flagged.

Usage (from the backend folder, venv active):
    python tools/build_dataset.py "path/to/all_medicine databased.csv"
"""

import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATASETS = os.path.normpath(os.path.join(HERE, "..", "..", "datasets"))
OLD_FILE = os.path.join(DATASETS, "FINAL_DATASET.csv")
OUT_FILE = os.path.join(DATASETS, "medicines.csv.gz")

EMPTY = {"", "na", "nan", "none", "not available"}


def key(name):
    return re.sub(r"\s+", " ", str(name).lower()).strip()


def join(values):
    seen, out = set(), []
    for v in values:
        v = str(v).strip()
        if v.lower() in EMPTY or v.lower() in seen:
            continue
        seen.add(v.lower())
        out.append(v)
    return ", ".join(out)


def clean_use(text):
    # "Treatment of Bacterial infections" -> "Bacterial infections"
    return re.sub(r"^(treatment|prevention) of\s+", "", str(text).strip(), flags=re.IGNORECASE)


def base_name(name):
    first = key(name).split(" ")[0] if key(name) else ""
    return first.strip("-.,")


def main(kaggle_file):
    print("Reading", kaggle_file)
    new = pd.read_csv(kaggle_file, dtype=str, low_memory=False).fillna("")
    old = pd.read_csv(OLD_FILE, dtype=str, low_memory=False).fillna("")
    old = old[~old["composition"].str.contains("AI Generated", na=False)]  # drop old AI rows

    subs_cols = [c for c in new.columns if re.fullmatch(r"substitute\d+", c)]
    side_cols = sorted([c for c in new.columns if re.fullmatch(r"sideEffect\d+", c)], key=lambda c: int(c[10:]))
    use_cols = [c for c in new.columns if re.fullmatch(r"use\d+", c)]

    out = pd.DataFrame({
        "name": new["name"].str.strip(),
        "substitutes": new[subs_cols].apply(join, axis=1),
        "side_effects": new[side_cols].apply(join, axis=1),
        "uses": new[use_cols].apply(lambda r: join(clean_use(x) for x in r), axis=1),
        "therapeutic_class": new["Therapeutic Class"].str.strip(),
        "chemical_class": new["Chemical Class"].str.strip().replace({"NA": ""}),
        "action_class": new["Action Class"].str.strip().replace({"NA": ""}),
        "habit_forming": new["Habit Forming"].str.strip(),
    })
    out["key"] = out["name"].map(key)
    out = out[out["key"] != ""]
    # Keep the most complete row for duplicate names.
    out["filled"] = (out[["substitutes", "side_effects", "uses"]] != "").sum(axis=1)
    out = out.sort_values("filled", ascending=False).drop_duplicates("key").drop(columns="filled")

    # Facts from the old dataset: composition, price, manufacturer.
    old["key"] = old["name"].map(key)
    old = old.drop_duplicates("key").set_index("key")
    old_comp = {k: join([r["composition"], r["composition2"]]) for k, r in old.iterrows()}
    for col in ("price", "manufacturer", "Is_discontinued"):
        out[col] = out["key"].map(old[col]).fillna("")

    # Medicines only in the old dataset (e.g. Crocin, Paracetamol) are kept too.
    extra = old[~old.index.isin(set(out["key"]))].reset_index()
    extra = pd.DataFrame({
        "name": extra["name"], "key": extra["key"], "substitutes": extra["substitutes"],
        "side_effects": extra["side_effects"], "uses": extra["uses"],
        "therapeutic_class": extra["therapeutic_class"], "price": extra["price"],
        "manufacturer": extra["manufacturer"], "Is_discontinued": extra["Is_discontinued"],
    }).fillna("")
    out = pd.concat([out, extra], ignore_index=True).fillna("")

    # Infer composition through the substitute graph.
    composition = {k: c for k, c in old_comp.items() if c}
    neighbours = {}
    for k, subs in zip(out["key"], out["substitutes"]):
        for s in subs.split(","):
            s = key(s)
            if s:
                neighbours.setdefault(k, set()).add(s)
                neighbours.setdefault(s, set()).add(k)
    known = set(composition)
    for _ in range(10):
        added = 0
        for k, ns in neighbours.items():
            if k in composition:
                continue
            for s in ns:
                if s in composition:
                    composition[k] = composition[s]
                    added += 1
                    break
        if not added:
            break

    out["composition"] = out["key"].map(composition).fillna("")
    out["composition_inferred"] = [("yes" if c and k not in known else "") for k, c in zip(out["key"], out["composition"])]
    out["base_name"] = out["name"].map(base_name)

    columns = ["name", "base_name", "composition", "composition_inferred", "price", "manufacturer",
               "Is_discontinued", "uses", "side_effects", "substitutes", "therapeutic_class",
               "chemical_class", "action_class", "habit_forming"]
    out = out[columns].sort_values("name", key=lambda s: s.str.lower())
    out.to_csv(OUT_FILE, index=False, compression="gzip")

    n = len(out)
    with_comp = (out["composition"] != "").sum()
    print(f"Wrote {OUT_FILE}")
    print(f"  medicines: {n:,}")
    print(f"  with composition: {with_comp:,} ({with_comp / n:.1%}), of which inferred: {(out['composition_inferred'] == 'yes').sum():,}")
    print(f"  with price: {(out['price'] != '').sum():,}")
    print(f"  file size: {os.path.getsize(OUT_FILE) / 1e6:.1f} MB")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
