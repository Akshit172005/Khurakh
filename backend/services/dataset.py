"""Load a medicine dataset and map its columns to the names Khurakh uses.

Works with the original FINAL_DATASET.csv and with common large Indian
medicine datasets, whatever they call their columns. Columns split across
numbered fields (use0..use4, sideEffect0..41, substitute0..4) are joined.
"""

import re

import pandas as pd

CANONICAL = {
    "name": ["name", "medicine_name", "medicinename", "drug_name", "drugname", "brand_name", "product_name", "product"],
    "base_name": ["base_name", "basename", "brand"],
    "price": ["price", "price₹", "mrp", "price_inr", "cost"],
    "composition": ["composition", "composition1", "short_composition1", "shortcomposition1", "salt_composition", "saltcomposition", "salt", "generic_name", "genericname"],
    "composition2": ["composition2", "short_composition2", "shortcomposition2"],
    "uses": ["uses", "use", "indications", "indication", "medicine_desc", "description"],
    "side_effects": ["side_effects", "sideeffects", "side_effect", "sideeffect", "adverse_effects"],
    "substitutes": ["substitutes", "substitute", "alternatives"],
    "therapeutic_class": ["therapeutic_class", "therapeuticclass", "category", "drug_class", "class"],
    "manufacturer": ["manufacturer", "manufacturer_name", "manufacturername", "company"],
    "Is_discontinued": ["is_discontinued", "isdiscontinued", "discontinued"],
    "composition_inferred": ["composition_inferred"],
    "composition_status": ["composition_status"],
    "habit_forming": ["habit_forming", "habitforming"],
    "action_class": ["action_class", "actionclass"],
}

# Fields that some datasets spread over numbered columns.
NUMBERED = {
    "uses": ["use"],
    "side_effects": ["sideeffect", "side_effect"],
    "substitutes": ["substitute"],
}


def _key(column):
    return re.sub(r"[^a-z0-9₹]", "", str(column).lower())


def _join_columns(df, columns):
    values = df[columns].fillna("").astype(str)
    return values.apply(lambda row: ", ".join(v.strip() for v in row if v.strip() and v.strip().lower() != "nan"), axis=1)


def load_dataset(path):
    try:
        raw = pd.read_csv(path, dtype=str, low_memory=False, encoding="utf-8")
    except UnicodeDecodeError:
        raw = pd.read_csv(path, dtype=str, low_memory=False, encoding="latin-1")
    raw = raw.fillna("")

    keys = {_key(c): c for c in raw.columns}
    out = pd.DataFrame(index=raw.index)

    for field, aliases in CANONICAL.items():
        source = next((keys[_key(a)] for a in aliases if _key(a) in keys), None)
        if source is not None:
            out[field] = raw[source].astype(str).str.strip()
            continue
        numbered = []
        for prefix in NUMBERED.get(field, []):
            numbered += [c for c in raw.columns if re.fullmatch(prefix + r"\d+", _key(c))]
        if numbered:
            numbered.sort(key=lambda c: int(re.sub(r"\D", "", c) or 0))
            out[field] = _join_columns(raw, numbered)
        else:
            out[field] = ""

    if (out["name"] == "").all():
        raise ValueError(f"Could not find a medicine name column in {path}. Columns: {list(raw.columns)}")

    out["price"] = out["price"].str.replace(r"[^0-9.]", "", regex=True)
    out = out[out["name"].str.strip() != ""].reset_index(drop=True)
    print(f"Loaded {len(out):,} medicines from {path}")
    return out
