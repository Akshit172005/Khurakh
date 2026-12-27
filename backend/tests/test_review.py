"""Problems found by an outside review, kept here so they can't come back.

The pairs are written out by hand on purpose. Building them from the rules in
interactions.py would let a deleted rule delete its own test.
"""

import itertools
import unittest

from test_safety import FakeRequest, api, ai, interactions, triage

NSAIDS = ("ibuprofen diclofenac aceclofenac naproxen aspirin ketorolac etoricoxib celecoxib piroxicam meloxicam indomethacin "
          "nimesulide lornoxicam ketoprofen flurbiprofen etodolac tenoxicam").split() + ["mefenamic acid"]
WARFARINS = ["warfarin", "acenocoumarol"]
THINNERS = WARFARINS + "rivaroxaban apixaban dabigatran edoxaban enoxaparin heparin dalteparin fondaparinux".split()
OPIOIDS = "tramadol codeine tapentadol morphine fentanyl buprenorphine pentazocine oxycodone pethidine".split()
SLEEPY = ("alprazolam clonazepam diazepam lorazepam clobazam nitrazepam chlordiazepoxide midazolam oxazepam etizolam zolpidem "
          "zopiclone gabapentin pregabalin").split()
NITRATES = ["isosorbide mononitrate", "isosorbide dinitrate", "nitroglycerin", "nicorandil"]
ED = "sildenafil tadalafil vardenafil avanafil".split()
SSRIS = "citalopram escitalopram sertraline fluoxetine paroxetine fluvoxamine venlafaxine desvenlafaxine duloxetine dapoxetine".split()
TRICYCLICS = "amitriptyline nortriptyline imipramine clomipramine doxepin dosulepin trimipramine".split()
BP = "ramipril enalapril lisinopril perindopril captopril telmisartan losartan olmesartan valsartan candesartan irbesartan azilsartan".split()
WATER = "furosemide torasemide hydrochlorothiazide chlorthalidone indapamide spironolactone".split()
STATIN_BLOCKERS = "clarithromycin erythromycin itraconazole ketoconazole".split()
IRON_CALCIUM = ["calcium", "calcium carbonate", "calcium citrate", "calcium citrate malate", "calcium acetate", "calcium lactate", "calcium gluconate",
                "calcium phosphate", "iron", "elemental iron", "ferrous ascorbate", "ferrous bisglycinate", "ferrous fumarate", "ferrous sulfate",
                "ferrous sulphate", "ferric pyrophosphate"]
OTHER_MINERALS = ["aluminium hydroxide", "magnesium", "magnesium hydroxide", "magnesium trisilicate", "magaldrate", "zinc", "zinc sulfate", "zinc gluconate", "sucralfate"]

TABLE = [
    (ED, NITRATES, "avoid"), (["simvastatin", "lovastatin"], STATIN_BLOCKERS, "avoid"), (["atorvastatin"], STATIN_BLOCKERS, "doctor"),
    (["linezolid"], SSRIS + TRICYCLICS + ["tramadol", "tapentadol", "pethidine"], "avoid"),
    (["clopidogrel"], ["omeprazole", "esomeprazole"], "avoid"), (["tizanidine"], ["ciprofloxacin", "fluvoxamine"], "avoid"),
    (["methotrexate"], ["trimethoprim", "sulfamethoxazole"], "avoid"), (["methotrexate"], NSAIDS, "doctor"),
    (["domperidone"], ["clarithromycin", "erythromycin", "itraconazole", "ketoconazole", "fluconazole", "levofloxacin", "escitalopram"], "avoid"),
    (NSAIDS, THINNERS, "doctor"), (THINNERS, ["clopidogrel", "prasugrel", "ticagrelor"], "doctor"),
    (["clopidogrel", "prasugrel", "ticagrelor"], [n for n in NSAIDS if n != "aspirin"], "doctor"),
    (OPIOIDS, SLEEPY, "doctor"), (["tramadol", "tapentadol", "pethidine"], SSRIS + TRICYCLICS, "doctor"),
    (["lithium"], NSAIDS + BP + WATER, "doctor"), (BP, ["spironolactone", "eplerenone", "amiloride", "triamterene", "potassium chloride", "potassium citrate"], "doctor"),
    (WARFARINS, ["metronidazole", "ciprofloxacin", "clarithromycin", "erythromycin", "fluconazole", "sulfamethoxazole", "amiodarone"], "doctor"),
    (SSRIS, NSAIDS, "doctor"), (NSAIDS, BP + WATER, "doctor"),
    (["ciprofloxacin", "levofloxacin", "ofloxacin", "norfloxacin", "moxifloxacin", "doxycycline", "minocycline", "tetracycline"],
     IRON_CALCIUM + OTHER_MINERALS, "timing"),
    (["thyroxine"], IRON_CALCIUM, "timing"),
]


def levels(a, b, names=("a tablet", "b tablet")):
    return [f["level"] for f in interactions.check([{"name": names[0], "composition": a}, {"name": names[1], "composition": b}])]


class EveryPair(unittest.TestCase):
    def test_table(self):
        wrong = [(a, b, want, levels(a, b)) for left, right, want in TABLE for a in left for b in right
                 if want not in levels(a, b) or want not in levels(b, a)]
        self.assertEqual(wrong, [])

    def test_two_painkillers_and_two_thinners(self):
        self.assertEqual([p for p in itertools.combinations(NSAIDS, 2) if levels(*p)[:1] != ["avoid"]], [])
        self.assertEqual([p for p in itertools.combinations(THINNERS, 2) if "doctor" not in levels(*p)], [])

    def test_salt_names(self):
        for a, b in (("Sildenafil Citrate (50mg)", "Isosorbide Dinitrate (10mg)"), ("Diclofenac Potassium (50mg)", "Warfarin Sodium (5mg)"),
                     ("Atorvastatin Calcium", "Clarithromycin"), ("Clopidogrel Bisulfate", "Omeprazole Magnesium"), ("Losartan Potassium", "Spironolactone"),
                     ("Morphine Sulphate", "Diazepam"), ("Codeine Phosphate", "Diazepam"), ("Paracetamol BP", "Paracetamol"),
                     ("Sildenafil", "Isosorbide-5-Mononitrate"), ("Diclofenac Epolamine", "Ibuprofen Lysinate"), ("Lithium Carbonate", "Ibuprofen")):
            self.assertTrue(levels(a, b), f"{a} + {b}")

    def test_minerals_are_not_mixed_up(self):
        for a, b in (("Potassium Clavulanate", "Telmisartan"), ("Zinc Oxide", "Ciprofloxacin"), ("Sodium Citrate", "Sodium Phosphate"), ("Calcium Dobesilate", "Thyroxine")):
            self.assertEqual(levels(a, b), [], f"{a} + {b}")

    def test_warning_uses_the_name_on_the_strip(self):
        text = interactions.check([{"name": "x", "composition": "Escitalopram Oxalate (10mg)"}, {"name": "y", "composition": "Escitalopram Oxalate (5mg)"}])[0]
        self.assertIn("escitalopram", text["text"])
        self.assertIn("escitalopram", text["text_hi"])

    def test_heart_patients_on_clopidogrel_and_low_aspirin_are_not_alarmed(self):
        self.assertEqual(levels("Clopidogrel (75mg)", "Aspirin (75mg)"), [])


class RealProducts(unittest.TestCase):
    def ask(self, *names):
        for n in names:
            self.assertIn(n, api.row_of_name)
        found = api.check_interactions(api.InteractionRequest(medicines=[{"name": n} for n in names]))
        return [c["level"] for c in found["clashes"]], {u["reason"] for u in found["unsure"]}, found

    def test_hidden_third_ingredient(self):
        for name in ("abinac-plus tablet", "abnim cold & flu tablet", "acebust-cold tablet"):
            seen, unsure, found = self.ask(name, "dolo 650 tablet")
            self.assertEqual((seen, unsure), (["doctor"], {"two_only"}), name)
            self.assertIn("may be missing an ingredient", found["clashes"][0]["text"])

    def test_swallowed_products_are_checked(self):
        for a, b, want in (("aldom 1mg/ml drop", "althrocin 100mg drop", "avoid"), ("nimol 50mg drop", "brufen 400 tablet", "avoid"),
                           ("calsym-plus soft gel capsule", "eltroxin 100mcg tablet", "timing"), ("gastric gel tablet", "abact 500mg tablet", "timing"),
                           ("midazom 0.5 nasal spray", "acema 50mg injection", "doctor"), ("accetiz 100 mg/2 mg tablet", "abact 250mg tablet", "avoid")):
            self.assertIn(want, self.ask(a, b)[0], f"{a} + {b}")

    def test_applied_products_dont_raise_alarms(self):
        for a, b in (("acular  ophthalmic solution", "brufen 400 tablet"), ("lyser-d spray", "brufen 400 tablet"), ("nizral 2% solution", "simvotin 20 tablet")):
            self.assertEqual(self.ask(a.strip() if a in api.row_of_name else a, b)[0], [], a)

    def test_ai_written_entry_is_marked(self):
        found = api.check_interactions(api.InteractionRequest(medicines=[{"name": "madeupol", "composition": "Paracetamol (500mg)"}, {"name": "dolo 650 tablet"}]))
        self.assertEqual(found["clashes"][0]["level"], "avoid")
        self.assertEqual(found["unsure"][0]["reason"], "ai")

    def test_full_list_plus_one(self):
        api.InteractionRequest(medicines=[{"name": "x"}] * 21)


class ChatWithoutAI(unittest.TestCase):
    def setUp(self):
        self.chat, self.budget = ai.chat, api.security.check_ai_budget

        def down(*args, **kwargs):
            raise ai.AIUnavailable("test")
        ai.chat, api.security.check_ai_budget = down, lambda request: True

    def tearDown(self):
        ai.chat, api.security.check_ai_budget = self.chat, self.budget

    def ask(self, message, medicines=""):
        return api.chat(FakeRequest(), api.ChatRequest(message=message, about={"medicines": medicines}))["reply"]

    def test_every_medicine_named_is_checked(self):
        self.assertIn("suhagra", self.ask("can I take suhagra with ibuprofen, azithral, montair and sorbitrate").split("Don’t stop")[0])
        for reply in (self.ask("Can I take azithral 500, montair lc and combiflam with dolo 650?"),
                      self.ask("Can I take dolo 650?", "azithral 500, montair lc, allegra 120, combiflam")):
            self.assertTrue(reply.startswith("**Don’t take"), reply[:200])
            self.assertIn("dolo 650 tablet", reply)
            self.assertNotIn("dolo 500", reply)

    def test_says_what_was_checked(self):
        reply = self.ask("can I take warf 5 with azithral and pan d")
        self.assertRegex(reply, r"We checked only: warf 5.*azithral.*pan-d")
        self.assertIn("it was not checked", reply)

    def test_same_ingredient_by_name(self):
        self.assertTrue(self.ask("can I take ibuprofen with combiflam").startswith("**Don’t take"))

    def test_hindi_letters(self):
        self.assertIn("साथ में न लें", self.ask("क्या मैं डोलो 650 और कॉम्बिफ्लेम साथ ले सकता हूँ?"))

    def test_the_ai_is_told_too(self):
        facts = api._catalogue_facts("Can I take azithral 500, montair lc and combiflam with dolo 650?")[0]
        self.assertIn("WARNING", facts)

    def test_warning_is_added_to_ai_answers(self):
        ai.chat = lambda *a, **k: {"reply": "It is generally safe.", "urgency": "none", "medicines": [], "follow_ups": [], "specialist": ""}
        self.assertTrue(self.ask("can I take combiflam with dolo 650?").startswith("**Don’t take"))
        self.assertIn("We checked only:", self.ask("can I take azithral with montair?"))
        self.assertEqual(self.ask("what is dolo 650"), "It is generally safe.")

    def test_poison_number_is_always_there(self):
        self.assertIn("1800 116 117", self.ask("what is dolo 650"))


class Overdose(unittest.TestCase):
    def test_overdoses(self):
        for text in ("My 3 year old son ate 8 dolo 650 tablets", "maine 20 dolo 650 goli kha li", "maine dolo 650 ki poori patti kha li",
                     "मैंने dolo 650 की 20 गोलियाँ खा ली हैं", "मैंने डोलो की २० गोलियां खा ली", "my baby swallowed a tablet", "bachche ne dawa kha li",
                     "बच्चे ने दवा खा ली", "I took 15 crocin tablets", "she has taken a whole strip of alprax"):
            self.assertEqual(triage.check(text), "poison", text)

    def test_ordinary_questions(self):
        for text in ("I took dolo 650 tablet, can I have milk?", "maine dolo 650 kha li, ab chai pi sakte hain?", "I took thyronorm 50 mcg tablets for 5 years",
                     "can I take 2 tablets of dolo", "मैंने dolo 650 खा ली, क्या दूध पी सकता हूँ?", "I have taken azithral 500 for 5 days", "what is the dose of dolo for a child"):
            self.assertIsNone(triage.check(text), text)


if __name__ == "__main__":
    unittest.main()
