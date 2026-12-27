"""Safety checks that must never break. They need no internet and no AI key.

    cd backend && python -m unittest discover tests -v
"""

import os
import sys
import unittest

os.environ.setdefault("GROQ_API_KEY", "not-a-real-key")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import api  # noqa: E402
from services import ai, interactions, triage  # noqa: E402
from test_cases import SEARCH_CASES  # noqa: E402


class FakeRequest:
    client = None
    headers = {}


def worst(*compositions, names=None):
    """The most serious level found between medicines with these ingredients."""
    names = names or [f"medicine {n}" for n in range(len(compositions))]
    found = interactions.check([{"name": n, "composition": c} for n, c in zip(names, compositions)])
    return found[0]["level"] if found else None


class Clashes(unittest.TestCase):
    AVOID = [("Paracetamol (650mg)", "Ibuprofen (400mg), Paracetamol (325mg)"),
             ("Acetaminophen (325mg), Tramadol (37.5mg)", "Paracetamol (500mg)"),
             ("Sildenafil (50mg)", "Isosorbide Mononitrate (20mg)"), ("Tadalafil (10mg)", "Nitroglycerin (2.6mg)"),
             ("Ibuprofen (400mg)", "Diclofenac (50mg)"), ("Aceclofenac (100mg)", "Aceclofenac (100mg), Paracetamol (325mg)"),
             ("Simvastatin (20mg)", "Clarithromycin (500mg)"), ("Clopidogrel (75mg)", "Esomeprazole (40mg)"),
             ("Domperidone (10mg)", "Levofloxacin (500mg)"), ("Linezolid (600mg)", "Escitalopram Oxalate (10mg)")]
    DOCTOR = [("Aspirin (75mg)", "Ibuprofen (400mg)"), ("Warfarin (5mg)", "Diclofenac (50mg)"), ("Warfarin (5mg)", "Metronidazole (400mg)"),
              ("Tramadol (50mg)", "Alprazolam (0.25mg)"), ("Telmisartan (40mg)", "Spironolactone (25mg)"),
              ("Methotrexate (7.5mg)", "Naproxen (250mg)"), ("Atorvastatin (10mg)", "Erythromycin (500mg)"),
              ("Omeprazole (20mg)", "Esomeprazole (40mg)")]
    TIMING = [("Ciprofloxacin (500mg)", "Calcium Carbonate (1250mg)"), ("Thyroxine (50mcg)", "Ferrous Ascorbate (100mg)")]
    NOTHING = [("Paracetamol (650mg)", "Azithromycin (500mg)"), ("Pantoprazole (40mg)", "Clopidogrel (75mg)"), ("Metformin (500mg)", "Glimepiride (1mg)")]

    def test_levels(self):
        for level, pairs in (("avoid", self.AVOID), ("doctor", self.DOCTOR), ("timing", self.TIMING), (None, self.NOTHING)):
            for a, b in pairs:
                with self.subTest(a=a, b=b):
                    self.assertEqual(worst(a, b), level)
                    self.assertEqual(worst(b, a), level, "order must not matter")

    def test_creams_dont_raise_false_alarms(self):
        self.assertIsNone(worst("Ketoconazole (2% w/w)", "Simvastatin (20mg)", names=["x cream", "y tablet"]))

    def test_heart_spray_still_counts(self):
        self.assertEqual(worst("Nitroglycerin (0.4mg)", "Sildenafil (50mg)", names=["x spray", "y tablet"]), "avoid")

    def test_every_rule_is_complete(self):
        for rule_id, g1, g2, level, en, hi, source in interactions.RULES:
            with self.subTest(rule=rule_id):
                self.assertIn(level, interactions.LEVELS)
                self.assertTrue(g1 in interactions.LABELS and g2 in interactions.LABELS and en and hi)
                self.assertTrue(source.startswith("https://"))
        for name in interactions.NAMED:
            self.assertEqual(interactions.canonical(name), name)


class Interactions(unittest.TestCase):
    def ask(self, *names):
        return api.check_interactions(api.InteractionRequest(medicines=[{"name": n} for n in names]))

    def test_real_products(self):
        found = self.ask("dolo 650 tablet", "combiflam tablet")
        self.assertEqual(found["clashes"][0]["rule"], "paracetamol")
        self.assertEqual(found["unsure"], [])

    def test_says_when_it_cannot_check(self):
        self.assertEqual(self.ask("something nobody sells")["unsure"][0]["reason"], "no_ingredients")
        self.assertEqual(self.ask("celfast plus 100 mg/500 mg/15 mg tablet")["unsure"][0]["reason"], "missing")

    def test_entry_named_after_its_ingredient(self):
        self.assertEqual(self.ask("Warfarin", "brufen 400 tablet")["clashes"][0]["rule"], "bleeding")


class WithoutAI(unittest.TestCase):
    def setUp(self):
        self.chat, self.budget = ai.chat, api.security.check_ai_budget

        def down(*args, **kwargs):
            raise ai.AIUnavailable("test")
        ai.chat = down
        api.security.check_ai_budget = lambda request: True

    def tearDown(self):
        ai.chat, api.security.check_ai_budget = self.chat, self.budget

    def ask(self, message, **more):
        return api.chat(FakeRequest(), api.ChatRequest(message=message, **more))

    def test_still_warns(self):
        answer = self.ask("Can I take Dolo 650 with Combiflam?")
        self.assertTrue(answer["from_list"])
        self.assertTrue(answer["reply"].startswith("**Don’t take"))
        self.assertIn("साथ में न लें", self.ask("Dolo 650 और Combiflam साथ में?")["reply"])
        self.assertIn("bleeding", self.ask("ibuprofen with warfarin?")["reply"])

    def test_never_implies_safe(self):
        self.assertIn("doesn’t mean they are safe", self.ask("azithral 500 with dolo 650")["reply"])

    def test_emergency_numbers_come_first(self):
        for text in ("I took 30 tablets of dolo", "chest pain after taking dolo 650", "I want to die"):
            answer = self.ask(text)
            self.assertTrue(answer["help"]["calls"], text)
            self.assertFalse(answer["reply"], text)

    def test_unknown_question_says_so(self):
        self.assertEqual(self.ask("why is the sky blue")["error"], "ai_unavailable")


class Search(unittest.TestCase):
    # Typos where another real brand is just as close. The right one must still be on the list.
    CLOSE_TYPOS = {"atrax", "dollo", "montiar"}

    def test_cases(self):
        wrong = []
        for query, kind, expected in SEARCH_CASES:
            name = api.index.search(query, limit=1)
            row = api.row_payload(name[0][0]) if name else {"name": "", "composition": ""}
            ok = (expected in f"{row['name']} {row['composition']}".lower() if kind == "generic" else
                  row["name"].lower().startswith(expected) if kind == "brand" else
                  row["name"].lower().startswith(expected[0]) and expected[1] in row["name"])
            if not ok and query not in self.CLOSE_TYPOS:
                wrong.append((query, row["name"]))
        self.assertEqual(wrong, [])

    def test_close_typos_are_listed(self):
        for query, brand in (("atrax", "atarax"), ("dollo", "dolo"), ("montiar", "montair")):
            names = [r["name"].lower() for r in api.search(query)["results"]]
            self.assertTrue(any(n.split()[0] == brand for n in names), f"{query}: {names}")

    def test_variant_and_strength(self):
        for query, start in (("wellgesic sp", "wellgesic sp"), ("simlo 10mg", "simlo 10mg"), ("simlo 10 mg", "simlo 10mg")):
            self.assertTrue(api.search(query)["results"][0]["name"].startswith(start), query)

    def test_open_by_name(self):
        self.assertEqual(api.medicine_by_name("DOLO 650 Tablet")["medicine"]["name"], "dolo 650 tablet")


class Browse(unittest.TestCase):
    def test_condition_narrows_a_category(self):
        every = api.medicines_by_class("DERMA")
        acne = api.medicines_by_class("derma", use="Acne", limit=100)
        self.assertEqual(every["total"], every["class_total"])
        self.assertLess(acne["total"], every["total"])
        self.assertEqual(len(acne["results"]), 100)
        self.assertTrue(all("acne" in r["uses"].lower() for r in acne["results"]))
        self.assertIn(("Acne", acne["total"]), [(u["name"], u["count"]) for u in every["uses"]])

    def test_unknown_names_find_nothing(self):
        self.assertEqual(api.medicines_by_class("nonsense")["results"], [])
        self.assertEqual(api.medicines_by_class("DERMA", use="nonsense")["results"], [])


class Emergencies(unittest.TestCase):
    def test_triage(self):
        for text, expected in (("I can't breathe", "emergency"), ("mujhe seene mein dard hai", "emergency"), ("सीने में दर्द हो रहा है", "emergency"),
                               ("what are the side effects of dolo", None), ("can ibuprofen cause a stroke?", None)):
            self.assertEqual(triage.check(text), expected, text)


if __name__ == "__main__":
    unittest.main()
