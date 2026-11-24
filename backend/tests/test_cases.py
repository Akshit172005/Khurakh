"""Test cases for measuring Khurakh search and scan accuracy.

Each search case is (query, kind, expected):
  kind "brand"    -> top result's brand (base name) must equal expected
  kind "strength" -> top result's brand must equal expected[0] and its
                     name must contain the strength expected[1]
  kind "generic"  -> top result's composition must contain expected
"""

SEARCH_CASES = [
    # Brand name only
    ("augmentin", "brand", "augmentin"),
    ("allegra", "brand", "allegra"),
    ("azee", "brand", "azee"),
    ("asthalin", "brand", "asthalin"),
    ("alprax", "brand", "alprax"),
    ("atarax", "brand", "atarax"),
    ("avil", "brand", "avil"),
    ("ascoril", "brand", "ascoril"),
    ("azithral", "brand", "azithral"),
    ("aciloc", "brand", "aciloc"),
    # Typos (as typed by users or misread by OCR)
    ("augmentn", "brand", "augmentin"),
    ("azitral", "brand", "azithral"),
    ("alegra", "brand", "allegra"),
    ("asthaline", "brand", "asthalin"),
    ("atrax", "brand", "atarax"),
    ("aciloc tablet", "brand", "aciloc"),
    # Brand + strength
    ("azithral 500", "strength", ("azithral", "500")),
    ("augmentin 625", "strength", ("augmentin", "625")),
    ("allegra 180", "strength", ("allegra", "180")),
    ("alprax 0.25", "strength", ("alprax", "0.25")),
    ("azee 250", "strength", ("azee", "250")),
    # Common brands outside the letter "A" (new catalogue)
    ("dolo 650", "strength", ("dolo", "650")),
    ("combiflam", "brand", "combiflam"),
    ("pan 40", "strength", ("pan", "40")),
    ("calpol 500", "strength", ("calpol", "500")),
    ("montair 10", "strength", ("montair", "10")),
    ("telma 40", "strength", ("telma", "40")),
    ("thyronorm", "brand", "thyronorm"),
    ("glycomet", "brand", "glycomet"),
    ("ecosprin 75", "strength", ("ecosprin", "75")),
    ("dollo", "brand", "dolo"),
    ("combiflem", "brand", "combiflam"),
    ("thyronrm", "brand", "thyronorm"),
    ("montiar", "brand", "montair"),
    # Generic / ingredient name
    ("azithromycin", "generic", "azithromycin"),
    ("amoxycillin", "generic", "amoxycillin"),
    ("cetirizine", "generic", "cetirizine"),
    ("atorvastatin", "generic", "atorvastatin"),
    ("paracetamol", "generic", "paracetamol"),
    ("amlodipine", "generic", "amlodipine"),
    ("pantoprazole", "generic", "pantoprazole"),
]

# Synthetic strip images: lines of text drawn on an image, and the brand
# the scanner should identify. They mimic real strips: brand + strength,
# generic name, packaging words and manufacturer.
SCAN_CASES = [
    (["AZITHRAL 500", "Azithromycin Tablets IP 500 mg", "Alembic"], "azithral"),
    (["AUGMENTIN 625 DUO", "Amoxycillin and Potassium", "Clavulanate Tablets IP"], "augmentin"),
    (["ALLEGRA 120", "Fexofenadine Hydrochloride", "Tablets IP 120 mg", "Sanofi"], "allegra"),
    (["ALPRAX 0.25", "Alprazolam Tablets IP", "Torrent"], "alprax"),
    (["ATARAX 25", "Hydroxyzine Tablets IP", "10 Tablets"], "atarax"),
    (["AVIL 25", "Pheniramine Maleate", "Tablets IP 25 mg"], "avil"),
    (["ACILOC 150", "Ranitidine Tablets IP", "Cadila"], "aciloc"),
    (["AZEE 500", "Azithromycin Tablets", "Cipla Ltd"], "azee"),
    (["ATORVA 10", "Atorvastatin Tablets IP 10 mg", "Zydus"], "atorva"),
    (["AMLONG 5", "Amlodipine Tablets IP 5 mg", "Micro Labs"], "amlong"),
    (["DOLO 650", "Paracetamol Tablets IP 650 mg", "Micro Labs Limited"], "dolo"),
    (["Combiflam", "Ibuprofen and Paracetamol Tablets", "Sanofi"], "combiflam"),
    (["PAN 40", "Pantoprazole Gastro-resistant", "Tablets IP 40 mg", "Alkem"], "pan"),
    (["MONTAIR 10", "Montelukast Sodium Tablets IP", "Cipla"], "montair"),
    (["TELMA 40", "Telmisartan Tablets IP 40 mg", "Glenmark"], "telma"),
    (["THYRONORM 50", "Thyroxine Sodium Tablets IP", "Abbott"], "thyronorm"),
    (["ECOSPRIN 75", "Aspirin Gastro-resistant Tablets IP", "USV"], "ecosprin"),
    (["GLYCOMET 500", "Metformin Hydrochloride Tablets IP", "USV"], "glycomet"),
    # Multi-product brands: the ingredient and strength on the strip must match.
    # (Expected = brand, words the product name must contain.) The first one is
    # a real strip that was identified as Clobazam before the fix.
    (["4 x 5 x 10 Tablets", "Paracetamol Tablets IP 650 mg", "Genericart"], ("genericart", "paracetamol 650")),
    (["Paracetamol Tablets IP 500 mg", "Genericart"], ("genericart", "paracetamol 500")),
    (["Amlodipine Tablets IP 5 mg", "Genericart"], ("genericart", "amlodipine 5mg")),
]
