"""Medicine matching for Khurakh.

Matches a typed query or OCR text against the catalogue in tiers:

  100  exact product name             "azithral 500 tablet"
   90  exact brand (base name)        "azithral"
   85  product name starts with query "azithral 5"
   70  ingredient (generic) name      "azithromycin"
50-70  brand with a typo              "azitral"  -> azithral
   60  ingredient with a typo         "azithromicin"

Within a tier, results that contain the strength from the query
(e.g. "500") come first, then tablets, then medicines still on sale.
"""

import heapq
import re
from bisect import bisect_left
from difflib import SequenceMatcher, get_close_matches

import pandas as pd

# Words printed on packaging that never identify a medicine. If they are
# not skipped they get fuzzy-matched to unrelated brands.
PACKAGING_WORDS = {
    "tablet", "tablets", "tab", "tabs", "tabletas", "capsule", "capsules", "cap",
    "syrup", "suspension", "oral", "injection", "drops", "drop", "cream",
    "ointment", "gel", "solution", "lotion", "powder", "sachet", "inhaler",
    "film", "coated", "dispersible", "chewable", "sustained", "release",
    "strip", "strips", "pack", "each", "contains", "dosage", "store", "keep",
    "children", "reach", "schedule", "drug", "prescription", "only", "warning",
    "manufactured", "marketed", "batch", "expiry", "date", "price", "inclusive",
    "taxes", "pharma", "pharmaceuticals", "pharmaceutical", "limited", "ltd",
    "pvt", "india", "laboratories", "labs", "healthcare", "industries", "and",
    "with", "for", "the", "use", "mrp", "exp", "mfg", "rs",
    # Units and pharmacopoeia marks
    "mg", "mcg", "ml", "gm", "ip", "bp", "usp",
    # Salt forms that follow an ingredient name
    "hydrochloride", "hcl", "maleate", "potassium", "sodium", "clavulanate",
    "trihydrate", "dihydrate", "anhydrous", "sulphate", "sulfate", "citrate",
    "phosphate", "acetate", "besylate", "besilate", "calcium", "magnesium",
}

NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?\b")


def parse_ingredients(text):
    """'Amoxycillin (500mg) , Clavulanic Acid (125mg)' -> ['amoxycillin', 'clavulanic acid'].
    Also handles 'Paracetamol 500mg + Caffeine 30mg' style text."""
    text = re.sub(r"\([^)]*\)", " ", str(text or ""))
    found = []
    for part in re.split(r"[,+/;]| and ", text, flags=re.IGNORECASE):
        words = [w for w in normalize(part).split()
                 if re.search(r"[a-z]", w) and not re.fullmatch(r"[\d.%]+[a-z/]{0,4}", w)
                 and w not in ("mg", "mcg", "ml", "gm", "w", "v", "iu", "not", "available", "na")]
        name = " ".join(words).strip()
        if len(name) >= 3:
            found.append(name)
    return found


# "100mg/325mg/15mg": one strength per ingredient. "125mg/5ml" is a syrup's
# strength per spoon, so a trailing ml is not counted.
COMBINED_STRENGTHS = re.compile(r"\d[\d.]*\s?(?:mg|mcg|iu|gm|g)?(?:\s?/\s?\d[\d.]*\s?(?:mg|mcg|iu|gm|g)?(?![\d.]*\s?ml))+", re.I)


def missing_ingredients(name, composition):
    """How many ingredients the name proves are missing from the composition.
    The source data holds two at most, so "100mg/325mg/15mg" listing two is one short."""
    listed = len([p for p in str(composition).split(",") if re.search(r"[A-Za-z]{3}", p)])
    if not listed:
        return 0
    counts = [m.group().count("/") + 1 for m in COMBINED_STRENGTHS.finditer(name) if re.search("[a-z]", m.group(), re.I)]
    named = max([1, len(re.findall(r"\d\s?%", name)), *counts])
    return max(0, named - listed)


def normalize(text):
    text = str(text or "").lower()
    text = re.sub(r"[^a-z0-9.%\s-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def split_query(text):
    """Return (words, numbers) from a query, dropping packaging words."""
    norm = normalize(text)
    # "10mg" and "10 mg" both mean strength 10.
    numbers = NUMBER_RE.findall(re.sub(r"(\d)(mg|mcg|ml|gm|g)\b", r"\1 \2", norm))
    words = []
    for token in re.split(r"[\s]+", norm):
        token = token.strip(".-")
        if not token or token in PACKAGING_WORDS:
            continue
        if re.fullmatch(r"[\d.%]+(mg|mcg|ml|gm|g)?", token):
            continue
        words.append(token)
    return words, numbers


class MedicineIndex:
    def __init__(self, df):
        self.df = df.reset_index(drop=True)
        names = self.df["name"].astype(str)
        self.name_n = names.map(normalize).tolist()

        base = self.df.get("base_name", pd.Series([""] * len(self.df))).astype(str).map(normalize)
        # Rows without a base name use the first word of the product name.
        self.base = [b if b and b != "not available" else (n.split(" ")[0] if n else "")
                     for b, n in zip(base, self.name_n)]

        self.ingredients = []
        for comp, comp2 in zip(self.df.get("composition", ""), self.df.get("composition2", "")):
            self.ingredients.append(parse_ingredients(f"{comp} , {comp2}"))

        self.discontinued = (self.df.get("Is_discontinued", "").astype(str).str.lower() == "true").tolist()

        # Lookup tables so search stays fast on 2.5 lakh+ rows.
        self.by_name = {}
        for i, n in enumerate(self.name_n):
            self.by_name.setdefault(n, []).append(i)
        self.sorted_names = sorted((n, i) for i, n in enumerate(self.name_n))
        self.sorted_keys = [n for n, _ in self.sorted_names]

        self.by_base = {}
        for i, b in enumerate(self.base):
            if b:
                self.by_base.setdefault(b, []).append(i)
        self.by_ingredient = {}
        for i, ings in enumerate(self.ingredients):
            for ing in ings:
                self.by_ingredient.setdefault(ing, []).append(i)
        self.base_list = list(self.by_base)
        self.ingredient_list = list(self.by_ingredient)

        # Typo matching only compares words with the same first letter.
        self.base_buckets = {}
        for b in self.base_list:
            self.base_buckets.setdefault(b[0], []).append(b)
        self.ingredient_buckets = {}
        for ing in self.ingredient_list:
            self.ingredient_buckets.setdefault(ing[0], []).append(ing)
        # First word of an ingredient -> its most common full name, so a strip
        # reading "Clavulanic ..." is recognised as "clavulanic acid".
        first_word = {}
        for ing, rows in self.by_ingredient.items():
            w = ing.split(" ")[0]
            if len(w) >= 5 and (w not in first_word or len(rows) > len(self.by_ingredient[first_word[w]])):
                first_word[w] = ing
        self.ingredient_by_word = first_word

        # Manufacturer words (e.g. "cipla", "torrent") are never brands.
        maker_words = set()
        for maker in self.df.get("manufacturer", pd.Series(dtype=str)).astype(str):
            for w in normalize(maker).split():
                if len(w) >= 4:
                    maker_words.add(w)
        self.stopwords = PACKAGING_WORDS | (maker_words - set(self.by_base))

    # ---------- ranking helpers ----------
    def _tiebreak(self, i, numbers):
        bonus = 0.0
        tokens = self.name_n[i].split()
        for num in numbers:
            if any(t == num or (t.startswith(num) and not t[len(num):len(num) + 1].isdigit()) for t in tokens):
                bonus += 5
        if "tablet" in tokens:
            bonus += 1
        if not self.discontinued[i]:
            bonus += 1
        if len(self.ingredients[i]) == 1:
            bonus += 0.5
        return bonus - len(self.name_n[i]) * 0.001

    def _rank(self, scores, numbers, limit):
        ranked = heapq.nlargest(limit, scores.items(), key=lambda kv: kv[1] + self._tiebreak(kv[0], numbers))
        return [(i, s) for i, s in ranked]

    def _prefix_rows(self, prefix, cap=300):
        rows = []
        pos = bisect_left(self.sorted_keys, prefix)
        while pos < len(self.sorted_keys) and self.sorted_keys[pos].startswith(prefix) and len(rows) < cap:
            rows.append(self.sorted_names[pos][1])
            pos += 1
        return rows

    @staticmethod
    def _close(word, buckets, n, cutoff):
        if not word:
            return []
        pool = [w for w in buckets.get(word[0], []) if abs(len(w) - len(word)) <= 3]
        return get_close_matches(word, pool, n=n, cutoff=cutoff)

    def _swapped(self, word):
        """Brands that are this word with two neighbouring letters swapped: "montiar" -> "montair"."""
        if len(word) < 4:
            return []
        return [w for w in dict.fromkeys(word[:n] + word[n + 1] + word[n] + word[n + 2:] for n in range(len(word) - 1))
                if w != word and w in self.by_base]

    # ---------- public API ----------
    def search(self, query, limit=10):
        """Return [(row_index, score)] for a typed query, best first."""
        words, numbers = split_query(query)
        if not words:
            return []
        phrase = " ".join(words)
        full = normalize(query)
        scores = {}

        def add(rows, score):
            for i in rows:
                if score > scores.get(i, 0):
                    scores[i] = score

        add(self.by_name.get(full, []), 100)
        for candidate in (phrase, words[0]):
            add(self.by_base.get(candidate, []), 90)
        # "wellgesic sp" and "wellgesic th" are different medicines: the ones with
        # the variant asked for go first, and without it a brand match is only a guess.
        variant = set(words[1:]) if words[0] in self.by_base else set()
        if variant and phrase not in self.by_base:
            rows = self.by_base[words[0]]
            matched = {i: len(variant & set(re.split(r"[\s-]+", self.name_n[i]))) for i in rows}
            most = max(matched.values())
            has_code = any(len(w) <= 3 for w in variant)  # "sp", "mr"; not "pain relief"
            for i in rows:
                if scores[i] == 90:
                    scores[i] = 95 if most and matched[i] == most else 80 if most or has_code else 90
        if len(phrase) >= 3:
            add(self._prefix_rows(phrase), 85)

        # Ingredient (generic) names, e.g. "paracetamol", "clavulanic acid".
        for ing in self.ingredient_list:
            if ing == phrase or ing.startswith(phrase + " ") or (len(phrase) >= 5 and ing.startswith(phrase)):
                add(self.by_ingredient[ing], 70)

        if not scores:
            # Typos: two letters swapped, then brand names, then ingredient names.
            for b in self._swapped(words[0]):
                add(self.by_base[b], 69)
            for b in self._close(words[0], self.base_buckets, 3, 0.75):
                ratio = SequenceMatcher(None, words[0], b).ratio()
                add(self.by_base[b], 50 + ratio * 20)
            for ing in self._close(phrase, self.ingredient_buckets, 2, 0.85):
                add(self.by_ingredient[ing], 60)

        ranked = self._rank(scores, numbers, limit)
        # "dollo" starts another brand's name ("dollos") but may be a typo of Dolo:
        # keep the last places for brands spelled almost the same.
        if len(words[0]) >= 4 and words[0] not in self.by_base and max(scores.values(), default=0) == 85:
            shown = {self.name_n[i].split()[0] for i, _ in ranked[:limit - 3]}
            near = [b for b in self._close(words[0], self.base_buckets, 8, 0.75) if b not in shown]
            near.sort(key=lambda b: -len(self.by_base[b]))  # brands sold in more versions are likelier
            near = list(dict.fromkeys([b for b in self._swapped(words[0]) if b not in shown] + near))
            best = [self._rank({i: 65 for i in self.by_base[b]}, numbers, 1)[0] for b in near[:3]]
            ranked = ranked[:limit - len(best)] + best
        return ranked

    def identify(self, lines):
        """Identify a medicine from OCR text lines of a strip.

        Returns a dict:
          row        best catalogue row index, or None
          confidence 0-1
          brand_word the word most likely to be the brand (for AI lookup)
          generic    an ingredient name seen on the strip, if any
        """
        text = " ".join(lines)
        numbers = [n.rstrip(".") for n in NUMBER_RE.findall(normalize(text))]
        # "1 g" / "1G" on a strip is 1000 mg, the way product names write it.
        for grams in re.findall(r"\b(\d+(?:\.\d+)?)\s*g(?:m|ram)?\b", normalize(text)):
            numbers.append(str(int(float(grams) * 1000)))

        candidates, generics, generic_line = [], [], None
        for line_no, line in enumerate(lines):
            for word in normalize(line).split():
                word = word.strip(".-")
                if len(word) < 3 or word in self.stopwords or not re.search(r"[a-z]", word):
                    continue
                if re.fullmatch(r"[\d.%]+[a-z]{0,3}", word):
                    continue
                ingredient = self._ingredient_of(word)
                if ingredient:
                    if ingredient not in generics:
                        generics.append(ingredient)
                    if generic_line is None:  # its line plus the next: the strength is often below it
                        generic_line = " ".join(lines[line_no:line_no + 2])
                    continue
                candidates.append((line_no, word))
        generic = generics[0] if generics else None
        # What the strip itself says it contains, e.g. "paracetamol 650".
        dose = NUMBER_RE.findall(normalize(generic_line)) if generic_line else []
        generic_phrase = f"{' '.join(generics)} {dose[0]}".strip() if generics and dose else " ".join(generics)

        # Every word that could be a brand, best first. OCR (especially in the
        # browser) reads decoration as short words ("dase", "cty") that happen
        # to be real brands, so longer brand names rank higher, typos only
        # count for words of 5+ letters, and a brand that fails the safety
        # checks below hands over to the next one instead of ending the search.
        ranked, seen = [], set()
        for order, (line_no, word) in enumerate(candidates):
            position_penalty = line_no * 2 + order * 0.5
            if word in self.by_base:
                base, score = word, 90 - position_penalty
            elif len(word) >= 5:
                close = self._close(word, self.base_buckets, 1, 0.82)
                if not close:
                    continue
                base = close[0]
                score = 50 + SequenceMatcher(None, word, base).ratio() * 30 - position_penalty
            else:
                continue
            if base in seen:
                continue
            seen.add(base)
            ranked.append((score + min(len(base), 10) * 0.6, score, base, word))
        ranked.sort(reverse=True)

        def fit(i):
            extra = max(0, self._ingredient_count(i) - max(1, len(generics)))
            return self._tiebreak(i, numbers) - 3 * extra

        for _, score, base, word in ranked:
            rows = self.by_base[base]
            confidence = min(score, 90) / 90
            if generics:
                # The ingredient printed on the strip must agree with the product.
                # Brands such as Genericart sell hundreds of different medicines.
                agree = {i: self._agreement(i, generics) for i in rows}
                if word != base:
                    # A typo-matched brand (e.g. maker "Stelon" -> brand "Stelonac")
                    # is only trusted if it contains nothing the strip doesn't list.
                    agree = {i: a for i, a in agree.items()
                             if not self._extra_ingredients(i, generics)}
                    if not agree:
                        continue
                top = max(agree.values())
                if top > 0:
                    rows = [i for i in agree if agree[i] == top]
                elif any(self.ingredients[i] for i in rows):
                    continue  # its known products contain something else: not this brand
                else:
                    confidence *= 0.8  # brand has no composition data to check
            elif self._is_house_brand(rows):
                continue  # a multi-product brand, and no ingredient to tell which
            return {
                "row": max(rows, key=fit),
                "confidence": round(confidence, 2),
                "brand_word": word,
                "generic": generic,
            }

        # No catalogue brand fits. The AI is asked about what the strip
        # clearly says: the ingredient and strength if one was read, else
        # the most likely brand word.
        if generics:
            brand_word = generic_phrase
        elif ranked:
            brand_word = ranked[0][3]
        else:
            brand_word = next((w for _, w in candidates if len(w) >= 4), None)
        return {"row": None, "confidence": 0.0, "brand_word": brand_word, "generic": generic}

    # ---------- identify helpers ----------
    def _ingredient_of(self, word):
        """The full ingredient name a strip word refers to, or None."""
        if word in self.by_ingredient:
            return word
        if word in self.ingredient_by_word:
            return self.ingredient_by_word[word]
        # Long ingredient names survive a misread letter or two
        # ("amoxycilly" -> "amoxycillin"); short words need a closer match.
        close = self._close(word, self.ingredient_buckets, 1, 0.82 if len(word) >= 8 else 0.9)
        if close:
            return close[0]
        if len(word) >= 8:
            first_words = [k for k in self.ingredient_by_word if k[0] == word[0]]
            close = self._close(word, {word[0]: first_words}, 1, 0.82)
            if close:
                return self.ingredient_by_word[close[0]]
        return None

    def _agreement(self, i, generics):
        """How many of the strip's ingredients this product contains."""
        name_words = set(re.split(r"[\s+/,-]+", self.name_n[i]))
        return sum(1 for g in generics
                   if g in self.ingredients[i] or g.split(" ")[0] in name_words)

    def _extra_ingredients(self, i, generics):
        """Ingredients this product has that the strip didn't mention."""
        seen = {g.split(" ")[0] for g in generics}
        return [ing for ing in self.ingredients[i] if ing.split(" ")[0] not in seen]

    def _ingredient_count(self, i):
        from_name = self.name_n[i].count("+") + 1
        return max(len(self.ingredients[i]), from_name)

    def _is_house_brand(self, rows):
        """A brand whose products have 3 or more different main ingredients."""
        mains = {self.ingredients[i][0] for i in rows if self.ingredients[i]}
        return len(mains) >= 3

    def same_ingredient(self, ingredient, limit=3, exclude=None):
        """Catalogue medicines containing an ingredient (for alternatives)."""
        ingredient = normalize(ingredient)
        key = ingredient if ingredient in self.by_ingredient else next(
            iter(self._close(ingredient, self.ingredient_buckets, 1, 0.85)), None)
        if not key:
            return []
        rows = heapq.nsmallest(limit + 5, self.by_ingredient[key],
                               key=lambda i: (self.discontinued[i], len(self.ingredients[i]),
                                              "tablet" not in self.name_n[i], len(self.name_n[i])))
        names = []
        for i in rows:
            name = str(self.df.at[i, "name"])
            if exclude and normalize(name) == normalize(exclude):
                continue
            names.append(name.title())
            if len(names) >= limit:
                break
        return names
