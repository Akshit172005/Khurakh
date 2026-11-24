"""Measure search and scan accuracy: old matching logic vs the new matcher.

Run from the backend folder (with the venv active):
    python tests/evaluate.py

Writes tests/accuracy_report.md. The scan test draws synthetic strip
images and reads them with the real EasyOCR pipeline.
"""

import os
import sys
import tempfile
import time
from difflib import SequenceMatcher

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.dirname(HERE)
sys.path.insert(0, BACKEND)
sys.path.insert(0, HERE)

from services.dataset import load_dataset  # noqa: E402
from services.matcher import MedicineIndex, normalize  # noqa: E402
from test_cases import SCAN_CASES, SEARCH_CASES  # noqa: E402

DATASET = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BACKEND, "..", "datasets", "medicines.csv.gz")
df = load_dataset(DATASET)
index = MedicineIndex(df)
name_to_row = {normalize(n): i for i, n in enumerate(df["name"])}


# ---------- old logic, copied from the previous api.py ----------
OLD_NAMES = df["name"].str.lower().str.strip()


def old_search(query):
    q = query.lower().strip()
    scores = OLD_NAMES.apply(lambda x: SequenceMatcher(None, q, x).ratio())
    exact = OLD_NAMES[OLD_NAMES == q]
    if not exact.empty:
        return [(exact.index[0], 1.0)]
    top = scores.sort_values(ascending=False).head(5)
    keep = [(i, s) for i, s in top.items() if s > 0.55 or q in OLD_NAMES[i]]
    return keep


OLD_OCR_REMOVE = {"tablet", "tablets", "capsule", "capsules", "mg", "ml", "manufactured", "batch", "expiry",
                  "exp", "mrp", "cipla", "sun", "pharma", "adystra", "ltd", "india", "strip", "pack", "ip", "usp"}


def old_scan(lines):
    import re
    candidates = []
    for text in lines:
        text = re.sub(r"[^A-Za-z0-9 ]", "", text).strip()
        if len(text) < 3 or text.lower() in OLD_OCR_REMOVE or any(c.isdigit() for c in text):
            continue
        candidates.append(text)
    seen, final = set(), []
    for w in candidates:
        if w.lower() not in seen:
            seen.add(w.lower())
            final.append(w)
    words = [w.lower() for w in " ".join(final[:2]).split()
             if len(w) >= 4 and not w.isdigit() and w.lower() not in ["tablet", "tabletas", "mg", "ml", "capsule", "strip"]]
    best, best_score = None, 0
    for w in words:
        res = old_search(w)
        if res and res[0][1] > best_score:
            best, best_score = res[0][0], res[0][1]
    return best


# ---------- checking ----------
def correct(row, kind, expected):
    if row is None:
        return False
    if kind == "brand":
        return index.base[row] == expected
    if kind == "strength":
        brand, strength = expected
        return index.base[row] == brand and strength in index.name_n[row]
    if kind == "generic":
        return any(expected in ing for ing in index.ingredients[row]) or index.name_n[row] == expected
    return False


def label(row):
    return "—" if row is None else df.at[row, "name"]


def run_search():
    rows, old_ok, new_ok, old_t, new_t = [], 0, 0, 0.0, 0.0
    for query, kind, expected in SEARCH_CASES:
        t = time.perf_counter(); old = old_search(query); old_t += time.perf_counter() - t
        t = time.perf_counter(); new = index.search(query, 10); new_t += time.perf_counter() - t
        o = old[0][0] if old else None
        n = new[0][0] if new else None
        ok_o, ok_n = correct(o, kind, expected), correct(n, kind, expected)
        old_ok += ok_o
        new_ok += ok_n
        rows.append(f"| `{query}` | {kind} | {'✅' if ok_o else '❌'} {label(o)} | {'✅' if ok_n else '❌'} {label(n)} |")
    n = len(SEARCH_CASES)
    return rows, old_ok, new_ok, n, old_t / n * 1000, new_t / n * 1000


def draw_strip(lines, path):
    h = 90 + 70 * len(lines)
    img = np.full((h, 1000, 3), 238, np.uint8)
    y = 90
    for k, line in enumerate(lines):
        scale, thick = (2.2, 5) if k == 0 else (1.1, 2)
        cv2.putText(img, line, (40, y), cv2.FONT_HERSHEY_DUPLEX if k == 0 else cv2.FONT_HERSHEY_SIMPLEX,
                    scale, (35, 35, 35), thick, cv2.LINE_AA)
        y += 85 if k == 0 else 60
    cv2.imwrite(path, img)


def run_scan():
    from services.ocr_service import read_lines
    rows, old_ok, new_ok, ocr_t = [], 0, 0, 0.0
    tmp = tempfile.mkdtemp()
    for k, (lines, brand) in enumerate(SCAN_CASES):
        path = os.path.join(tmp, f"strip_{k}.png")
        draw_strip(lines, path)
        t = time.perf_counter()
        read = [text for text, _ in read_lines(path)]
        ocr_t += time.perf_counter() - t
        o = old_scan(read)
        n = index.identify(read)["row"]
        if isinstance(brand, tuple):
            # Brand plus words the product name must contain, e.g. ("genericart", "paracetamol 650").
            name_ok = lambda r: r is not None and all(w in index.name_n[r] for w in brand[1].split())  # noqa: E731
            ok_o = correct(o, "brand", brand[0]) and name_ok(o)
            ok_n = correct(n, "brand", brand[0]) and name_ok(n)
            brand = f"{brand[0]} ({brand[1]})"
        else:
            ok_o, ok_n = correct(o, "brand", brand), correct(n, "brand", brand)
        old_ok += ok_o
        new_ok += ok_n
        rows.append(f"| {' / '.join(lines)} | {brand} | {'✅' if ok_o else '❌'} {label(o)} | {'✅' if ok_n else '❌'} {label(n)} |")
    return rows, old_ok, new_ok, len(SCAN_CASES), ocr_t / len(SCAN_CASES)


if __name__ == "__main__":
    s_rows, s_old, s_new, s_n, s_old_ms, s_new_ms = run_search()
    print(f"Search: old {s_old}/{s_n}, new {s_new}/{s_n}")
    c_rows, c_old, c_new, c_n, ocr_s = run_scan()
    print(f"Scan:   old {c_old}/{c_n}, new {c_new}/{c_n}")

    pct = lambda a, b: f"{a}/{b} ({round(100 * a / b)}%)"  # noqa: E731
    report = f"""# Khurakh accuracy report

Generated by `backend/tests/evaluate.py` on a catalogue of {len(df):,} medicines.
"Old" is the matching logic before the backend fix; "New" is `services/matcher.py`.

## Summary

| Test | Old | New |
|---|---|---|
| Search: top result correct | {pct(s_old, s_n)} | {pct(s_new, s_n)} |
| Scan: correct brand identified | {pct(c_old, c_n)} | {pct(c_new, c_n)} |
| Search time per query | {s_old_ms:.0f} ms | {s_new_ms:.1f} ms |
| OCR time per image (CPU) | {ocr_s:.1f} s | {ocr_s:.1f} s |

## Search cases

Kinds: **brand** = brand name, typos included; **strength** = brand and strength must both match;
**generic** = result must contain the ingredient.

| Query | Kind | Old top result | New top result |
|---|---|---|---|
{chr(10).join(s_rows)}

## Scan cases

Synthetic strip images (text drawn on an image), read with EasyOCR.

| Text on strip | Expected brand | Old result | New result |
|---|---|---|---|
{chr(10).join(c_rows)}

## Limitations

- Scan images are synthetic: clean fonts, no glare or curved foil. Real photos will score lower;
  add real strip photos to measure that.
- About 38% of catalogue medicines have no composition, so an ingredient search won't list them,
  and most compositions are inferred from substitutes rather than listed directly.
- "Old" here runs the old matching logic on the same new catalogue, so the comparison is fair.
"""
    out = os.path.join(HERE, "accuracy_report.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write(report)
    print("Report written to", out)
