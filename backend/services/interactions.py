"""Medicines that clash: a short, fixed list of well-known problems.

No AI is involved. Every rule names the page it came from. The list is not
complete, so "nothing found" must never be shown as "safe".

Levels, most serious first:
  avoid   don't take together unless the doctor who prescribed them says so
  doctor  ask a doctor or pharmacist first
  timing  fine together, but hours apart
"""

import re

from services.matcher import parse_ingredients

LEVELS = ("avoid", "doctor", "timing")

_DAILYMED = "https://dailymed.nlm.nih.gov/dailymed/"
_EMC = "https://www.medicines.org.uk/emc/product/"
_MEDLINE = "https://medlineplus.gov/druginfo/meds/"

GROUPS = {
    "nsaid": ["ibuprofen", "diclofenac", "aceclofenac", "naproxen", "aspirin", "ketorolac", "etoricoxib", "celecoxib",
              "piroxicam", "meloxicam", "indomethacin", "mefenamic acid", "nimesulide", "lornoxicam", "ketoprofen",
              "flurbiprofen", "etodolac", "tenoxicam"],
    "warfarin": ["warfarin", "acenocoumarol"],
    "blood_thinner": ["warfarin", "acenocoumarol", "rivaroxaban", "apixaban", "dabigatran", "edoxaban", "enoxaparin", "heparin",
                      "dalteparin", "fondaparinux"],
    "antiplatelet": ["clopidogrel", "prasugrel", "ticagrelor"],
    "lithium": ["lithium"],
    "tizanidine": ["tizanidine"],
    "tizanidine_no": ["ciprofloxacin", "fluvoxamine"],
    "trimethoprim": ["trimethoprim", "sulfamethoxazole"],
    "tricyclic": ["amitriptyline", "nortriptyline", "imipramine", "clomipramine", "doxepin", "dosulepin", "trimipramine"],
    "methotrexate": ["methotrexate"],
    "opioid": ["tramadol", "codeine", "tapentadol", "morphine", "fentanyl", "buprenorphine", "pentazocine", "oxycodone", "pethidine"],
    "benzo": ["alprazolam", "clonazepam", "diazepam", "lorazepam", "clobazam", "nitrazepam", "chlordiazepoxide",
              "midazolam", "oxazepam", "etizolam", "zolpidem", "zopiclone", "gabapentin", "pregabalin"],
    "ed_pill": ["sildenafil", "tadalafil", "vardenafil", "avanafil"],
    "nitrate": ["isosorbide mononitrate", "isosorbide dinitrate", "nitroglycerin", "nicorandil"],
    "simvastatin": ["simvastatin", "lovastatin"],
    "atorvastatin": ["atorvastatin"],
    "statin_blocker": ["clarithromycin", "erythromycin", "itraconazole", "ketoconazole"],
    "ssri": ["citalopram", "sertraline", "fluoxetine", "paroxetine", "fluvoxamine", "venlafaxine", "desvenlafaxine", "duloxetine", "dapoxetine"],
    "tramadol": ["tramadol", "tapentadol", "pethidine"],
    "linezolid": ["linezolid"],
    "clopidogrel": ["clopidogrel"],
    "omeprazole": ["omeprazole"],
    "bp_ace_arb": ["ramipril", "enalapril", "lisinopril", "perindopril", "captopril", "telmisartan", "losartan", "olmesartan",
                   "valsartan", "candesartan", "irbesartan", "azilsartan"],
    "potassium_up": ["spironolactone", "eplerenone", "amiloride", "triamterene", "potassium chloride", "potassium citrate"],
    "diuretic": ["furosemide", "torasemide", "hydrochlorothiazide", "chlorthalidone", "indapamide", "spironolactone"],
    "timed_antibiotic": ["ciprofloxacin", "ofloxacin", "norfloxacin", "moxifloxacin", "doxycycline", "minocycline", "tetracycline"],
    "mineral": ["calcium", "calcium carbonate", "calcium citrate", "calcium citrate malate", "calcium acetate", "calcium lactate",
                "calcium gluconate", "calcium phosphate", "iron", "elemental iron", "ferrous ascorbate",
                "ferrous bisglycinate", "ferrous fumarate", "ferrous sulfate", "ferrous sulphate", "ferric pyrophosphate", "magnesium",
                "magnesium hydroxide", "magnesium trisilicate", "aluminium hydroxide", "magaldrate", "zinc", "zinc sulfate",
                "zinc gluconate", "sucralfate"],
    "calcium_iron": ["calcium", "calcium carbonate", "calcium citrate", "calcium citrate malate", "calcium acetate", "calcium lactate",
                     "calcium gluconate", "calcium phosphate", "iron", "elemental iron", "ferrous ascorbate",
                     "ferrous bisglycinate", "ferrous fumarate", "ferrous sulfate", "ferrous sulphate", "ferric pyrophosphate"],
    "thyroxine": ["thyroxine"],
    "inr_up": ["metronidazole", "ciprofloxacin", "clarithromycin", "erythromycin", "fluconazole", "sulfamethoxazole", "amiodarone"],
    "domperidone": ["domperidone"],
    "domperidone_no": ["clarithromycin", "erythromycin", "itraconazole", "ketoconazole", "fluconazole", "ofloxacin", "citalopram"],
}

# Names shown to people, English and Hindi.
LABELS = {
    "nsaid": ("other painkillers like ibuprofen, diclofenac or aspirin", "ibuprofen, diclofenac या aspirin जैसी दूसरी दर्द की दवाएँ"),
    "warfarin": ("warfarin or acenocoumarol (blood thinners)", "warfarin या acenocoumarol (खून पतला करने वाली दवा)"),
    "blood_thinner": ("blood thinners such as warfarin, rivaroxaban or enoxaparin", "warfarin, rivaroxaban या enoxaparin जैसी खून पतला करने वाली दवाएँ"),
    "methotrexate": ("methotrexate", "methotrexate"),
    "opioid": ("strong painkillers such as tramadol or codeine", "tramadol या codeine जैसी तेज़ दर्द की दवाएँ"),
    "benzo": ("medicines that make you sleepy, such as alprazolam, clonazepam, zolpidem, pregabalin or gabapentin", "alprazolam, clonazepam, zolpidem, pregabalin या gabapentin जैसी नींद लाने वाली दवाएँ"),
    "ed_pill": ("sildenafil or tadalafil", "sildenafil या tadalafil"),
    "nitrate": ("heart medicines such as nitroglycerin, isosorbide or nicorandil", "nitroglycerin, isosorbide या nicorandil जैसी दिल की दवाएँ"),
    "simvastatin": ("simvastatin or lovastatin", "simvastatin या lovastatin"),
    "atorvastatin": ("atorvastatin", "atorvastatin"),
    "statin_blocker": ("clarithromycin, erythromycin, itraconazole or ketoconazole", "clarithromycin, erythromycin, itraconazole या ketoconazole"),
    "ssri": ("antidepressants such as escitalopram or sertraline", "escitalopram या sertraline जैसी डिप्रेशन की दवाएँ"),
    "tramadol": ("tramadol, tapentadol or pethidine", "tramadol, tapentadol या pethidine"),
    "linezolid": ("linezolid", "linezolid"),
    "clopidogrel": ("clopidogrel", "clopidogrel"),
    "antiplatelet": ("clopidogrel, prasugrel or ticagrelor", "clopidogrel, prasugrel या ticagrelor"),
    "lithium": ("lithium", "lithium"),
    "tizanidine": ("tizanidine", "tizanidine"),
    "tizanidine_no": ("ciprofloxacin or fluvoxamine", "ciprofloxacin या fluvoxamine"),
    "trimethoprim": ("co-trimoxazole or trimethoprim (antibiotics)", "co-trimoxazole या trimethoprim (एंटीबायोटिक)"),
    "tricyclic": ("medicines such as amitriptyline or nortriptyline", "amitriptyline या nortriptyline जैसी दवाएँ"),
    "omeprazole": ("omeprazole or esomeprazole", "omeprazole या esomeprazole"),
    "bp_ace_arb": ("blood pressure medicines such as telmisartan, losartan or ramipril", "telmisartan, losartan या ramipril जैसी BP की दवाएँ"),
    "potassium_up": ("spironolactone or potassium supplements", "spironolactone या पोटैशियम की दवाएँ"),
    "diuretic": ("water tablets such as furosemide or hydrochlorothiazide", "furosemide या hydrochlorothiazide जैसी पेशाब बढ़ाने वाली दवाएँ"),
    "timed_antibiotic": ("antibiotics such as ciprofloxacin or doxycycline", "ciprofloxacin या doxycycline जैसी एंटीबायोटिक"),
    "mineral": ("antacids, calcium, iron or zinc", "एंटासिड, कैल्शियम, आयरन या ज़िंक"),
    "calcium_iron": ("calcium or iron", "कैल्शियम या आयरन"),
    "thyroxine": ("thyroxine", "thyroxine"),
    "inr_up": ("metronidazole, ciprofloxacin, clarithromycin or fluconazole", "metronidazole, ciprofloxacin, clarithromycin या fluconazole"),
    "domperidone": ("domperidone", "domperidone"),
    "domperidone_no": ("clarithromycin, fluconazole, levofloxacin or escitalopram", "clarithromycin, fluconazole, levofloxacin या escitalopram"),
}

# (id, group, group, level, English, Hindi, source)
RULES = [
    ("nitrate", "ed_pill", "nitrate", "avoid",
     "Together they can drop blood pressure to a dangerous level.",
     "साथ लेने पर ब्लड प्रेशर खतरनाक रूप से गिर सकता है।", _MEDLINE + "a699015.html"),
    ("two_nsaids", "nsaid", "nsaid", "avoid",
     "Both are anti-inflammatory painkillers. Taking two raises the risk of stomach bleeding and gives little extra relief.",
     "दोनों सूजन और दर्द की एक ही तरह की दवाएँ हैं। साथ लेने से पेट में खून बहने का खतरा बढ़ता है और आराम ज़्यादा नहीं मिलता।", _EMC + "6578/smpc"),
    ("simvastatin", "simvastatin", "statin_blocker", "avoid",
     "The cholesterol medicine can build up in the body and damage muscles.",
     "कोलेस्ट्रॉल की दवा शरीर में बढ़ सकती है और मांसपेशियों को नुकसान पहुँचा सकती है।",
     _DAILYMED + "fda/fdaDrugXsl.cfm?type=display&setid=4fd79a00-7215-4fb5-8284-688687d99bef"),
    ("linezolid", "linezolid", "ssri", "avoid",
     "Together they can cause serotonin syndrome, a dangerous reaction with agitation, fever and shaking.",
     "साथ लेने पर सेरोटोनिन सिंड्रोम हो सकता है: बेचैनी, बुखार और कँपकँपी वाली खतरनाक प्रतिक्रिया।", _DAILYMED + "drugInfo.cfm?setid=2dac437f-b5ef-42dd-aa0b-1f4b9b45ef43"),
    ("tizanidine", "tizanidine", "tizanidine_no", "avoid",
     "The muscle relaxant can build up and cause very low blood pressure and extreme sleepiness.",
     "मांसपेशियों को ढीला करने वाली दवा शरीर में बहुत बढ़ सकती है, जिससे ब्लड प्रेशर बहुत गिर सकता है और बहुत नींद आ सकती है।",
     _DAILYMED + "lookup.cfm?setid=b694225c-1fa9-4726-89a6-fd3f87084248"),
    ("methotrexate_antibiotic", "methotrexate", "trimethoprim", "avoid",
     "Together they can stop the body making blood cells, which can be fatal.",
     "साथ लेने पर शरीर में खून की कोशिकाएँ बनना रुक सकता है, जो जानलेवा हो सकता है।",
     "https://sps.nhs.uk/articles/managing-interactions-with-methotrexate/"),
    ("clopidogrel", "clopidogrel", "omeprazole", "avoid",
     "This acidity medicine makes clopidogrel work less well at preventing clots. Your doctor can choose a different one.",
     "यह एसिडिटी की दवा clopidogrel का असर कम कर देती है, जो खून के थक्के रोकती है। डॉक्टर दूसरी दवा चुन सकते हैं।", _DAILYMED + "drugInfo.cfm?setid=86ee71f2-850e-4c8e-87f3-c7a618d59d95"),
    ("domperidone", "domperidone", "domperidone_no", "avoid",
     "Together they can disturb the heart’s rhythm.",
     "साथ लेने पर दिल की धड़कन की लय बिगड़ सकती है।", _EMC + "101741/smpc"),
    ("bleeding", "nsaid", "blood_thinner", "doctor",
     "Together they raise the risk of serious bleeding.",
     "साथ लेने पर ज़्यादा खून बहने का खतरा बढ़ता है।", _DAILYMED + "drugInfo.cfm?setid=ba8b4ead-d080-91e7-e053-2995a90a82fe"),
    ("two_thinners", "blood_thinner", "blood_thinner", "doctor",
     "Both thin the blood. Doctors sometimes give two for a short time, but it raises the risk of serious bleeding.",
     "दोनों खून पतला करती हैं। डॉक्टर कभी-कभी थोड़े समय के लिए दोनों देते हैं, पर इससे ज़्यादा खून बहने का खतरा बढ़ता है।", _MEDLINE + "a601210.html"),
    ("thinner_antiplatelet", "blood_thinner", "antiplatelet", "doctor",
     "Both make it harder for blood to clot, so serious bleeding is more likely.",
     "दोनों खून का थक्का बनने से रोकती हैं, इसलिए ज़्यादा खून बहने का खतरा बढ़ता है।", _MEDLINE + "a601210.html"),
    ("antiplatelet_nsaid", "antiplatelet", "nsaid", "doctor",
     "Together they raise the risk of bleeding, especially in the stomach.",
     "साथ लेने पर खून बहने का खतरा बढ़ता है, खासकर पेट में।", _MEDLINE + "a601040.html"),
    ("lithium_nsaid", "lithium", "nsaid", "doctor",
     "The painkiller can raise lithium to a harmful level.",
     "दर्द की दवा से शरीर में lithium खतरनाक स्तर तक बढ़ सकता है।", _MEDLINE + "a681039.html"),
    ("lithium_water", "lithium", "diuretic", "doctor",
     "The water tablet can raise lithium to a harmful level.",
     "पेशाब बढ़ाने वाली दवा से शरीर में lithium खतरनाक स्तर तक बढ़ सकता है।", _MEDLINE + "a681039.html"),
    ("tramadol_tricyclic", "tramadol", "tricyclic", "doctor",
     "Together they can cause extreme sleepiness, serotonin syndrome or fits.",
     "साथ लेने पर बहुत ज़्यादा नींद, सेरोटोनिन सिंड्रोम या दौरे पड़ सकते हैं।", _DAILYMED + "drugInfo.cfm?setid=93b12089-3a0f-4b57-abb1-2429cf31995d"),
    ("tramadol_linezolid", "tramadol", "linezolid", "avoid",
     "Together they can cause serotonin syndrome, a dangerous reaction with agitation, fever and shaking.",
     "साथ लेने पर सेरोटोनिन सिंड्रोम हो सकता है: बेचैनी, बुखार और कँपकँपी वाली खतरनाक प्रतिक्रिया।", _EMC + "13583/smpc"),
    ("tricyclic_linezolid", "tricyclic", "linezolid", "avoid",
     "Together they can cause serotonin syndrome, a dangerous reaction with agitation, fever and shaking.",
     "साथ लेने पर सेरोटोनिन सिंड्रोम हो सकता है: बेचैनी, बुखार और कँपकँपी वाली खतरनाक प्रतिक्रिया।", _EMC + "13583/smpc"),
    ("lithium_bp", "lithium", "bp_ace_arb", "doctor",
     "The blood pressure medicine can raise lithium to a harmful level.",
     "BP की दवा से शरीर में lithium खतरनाक स्तर तक बढ़ सकता है।", _DAILYMED + "drugInfo.cfm?setid=42bed965-4b8f-4471-bcc9-091f87238653"),
    ("methotrexate", "nsaid", "methotrexate", "doctor",
     "Methotrexate can build up and harm the blood and kidneys. Doctors who use both keep a close watch with tests.",
     "Methotrexate शरीर में बढ़कर खून और किडनी को नुकसान पहुँचा सकती है। दोनों देने पर डॉक्टर जाँच करवाते रहते हैं।", _EMC + "6578/smpc"),
    ("sedation", "opioid", "benzo", "doctor",
     "Together they can cause extreme sleepiness and slow, weak breathing, which can be fatal.",
     "साथ लेने पर बहुत ज़्यादा नींद आ सकती है और साँस धीमी पड़ सकती है, जो जानलेवा हो सकता है।", _DAILYMED + "drugInfo.cfm?setid=93b12089-3a0f-4b57-abb1-2429cf31995d"),
    ("atorvastatin", "atorvastatin", "statin_blocker", "doctor",
     "The level of atorvastatin can rise and harm muscles. A doctor may need to change the dose or pause it.",
     "Atorvastatin की मात्रा शरीर में बढ़कर मांसपेशियों को नुकसान पहुँचा सकती है। डॉक्टर खुराक बदल सकते हैं या कुछ दिन रोक सकते हैं।",
     _DAILYMED + "fda/fdaDrugXsl.cfm?setid=c3b70f79-45a3-0869-e053-2a95a90a3cdb"),
    ("serotonin", "tramadol", "ssri", "doctor",
     "Together they can cause serotonin syndrome or fits.",
     "साथ लेने पर सेरोटोनिन सिंड्रोम या दौरे पड़ सकते हैं।", _DAILYMED + "drugInfo.cfm?setid=93b12089-3a0f-4b57-abb1-2429cf31995d"),
    ("potassium", "bp_ace_arb", "potassium_up", "doctor",
     "Potassium in the blood can rise too high. Doctors who use both check it with blood tests.",
     "खून में पोटैशियम बहुत बढ़ सकता है। दोनों देने पर डॉक्टर खून की जाँच करवाते हैं।", _DAILYMED + "lookup.cfm?setid=25c32a8b-0389-2ed6-e054-00144ff8d46c"),
    ("inr", "warfarin", "inr_up", "doctor",
     "This can make the blood thinner too strong and cause bleeding. An extra INR test is usually needed.",
     "इससे खून पतला करने वाली दवा का असर बहुत बढ़ सकता है और खून बह सकता है। आम तौर पर INR की अतिरिक्त जाँच चाहिए।",
     _DAILYMED + "drugInfo.cfm?setid=ba8b4ead-d080-91e7-e053-2995a90a82fe"),
    ("ssri_bleeding", "ssri", "nsaid", "doctor",
     "Together they raise the risk of bleeding, especially in the stomach.",
     "साथ लेने पर खून बहने का खतरा बढ़ता है, खासकर पेट में।", _DAILYMED + "drugInfo.cfm?setid=2dac437f-b5ef-42dd-aa0b-1f4b9b45ef43"),
    ("kidney", "nsaid", "bp_ace_arb", "doctor",
     "Together they can strain the kidneys and weaken blood pressure control, more so in older or dehydrated people.",
     "साथ लेने पर किडनी पर ज़ोर पड़ सकता है और BP की दवा का असर घट सकता है, खासकर बुज़ुर्गों में या शरीर में पानी की कमी होने पर।",
     _DAILYMED + "fda/fdaDrugXsl.cfm?setid=af8a1392-67e8-8201-e053-2a95a90a0fce&type=display"),
    ("kidney_water", "nsaid", "diuretic", "doctor",
     "Together they can strain the kidneys, more so in older or dehydrated people.",
     "साथ लेने पर किडनी पर ज़ोर पड़ सकता है, खासकर बुज़ुर्गों में या शरीर में पानी की कमी होने पर।",
     _DAILYMED + "fda/fdaDrugXsl.cfm?setid=af8a1392-67e8-8201-e053-2a95a90a0fce&type=display"),
    ("antibiotic_mineral", "timed_antibiotic", "mineral", "timing",
     "Taken close together, the antibiotic may not be absorbed well. The gap depends on the antibiotic, so ask your pharmacist how many hours to leave.",
     "पास-पास लेने पर एंटीबायोटिक शरीर में ठीक से नहीं पहुँचती। कितने घंटे का अंतर रखना है, यह दवा पर निर्भर है; फ़ार्मासिस्ट से पूछें।", _MEDLINE + "a688016.html"),
    ("thyroid_mineral", "thyroxine", "calcium_iron", "timing",
     "Take thyroxine at least 4 hours away from calcium or iron.",
     "Thyroxine और कैल्शियम या आयरन के बीच कम से कम 4 घंटे का अंतर रखें।", _MEDLINE + "a682461.html"),
]

PARACETAMOL_SOURCE = "https://www.nhs.uk/medicines/paracetamol-for-adults/taking-paracetamol-for-adults-with-other-medicines-and-herbal-supplements/"

# ---------------- ingredient names ----------------
# The same medicine under two names must be seen as the same one.
SYNONYMS = {
    "acetaminophen": "paracetamol", "acetylsalicylic acid": "aspirin", "glyceryl trinitrate": "nitroglycerin",
    "amoxicillin": "amoxycillin", "albuterol": "salbutamol", "levothyroxine": "thyroxine", "frusemide": "furosemide",
    "torsemide": "torasemide", "isosorbide": "isosorbide mononitrate", "nicoumalone": "acenocoumarol", "dabigatran etexilate": "dabigatran",
    "esomeprazole": "omeprazole", "escitalopram": "citalopram", "levofloxacin": "ofloxacin", "levocetirizine": "cetirizine",
    "levosalbutamol": "salbutamol", "dexibuprofen": "ibuprofen", "dexketoprofen": "ketoprofen", "dexrabeprazole": "rabeprazole",
    "s-amlodipine": "amlodipine", "s-metoprolol": "metoprolol", "eszopiclone": "zopiclone",
    "isosorbide-5-mononitrate": "isosorbide mononitrate", "isosorbide 5 mononitrate": "isosorbide mononitrate",
    "sulphamethoxazole": "sulfamethoxazole", "cotrimoxazole": "sulfamethoxazole", "co-trimoxazole": "sulfamethoxazole",
    "meperidine": "pethidine", "dothiepin": "dosulepin", "low molecular weight heparin": "heparin",
}
SALTS = re.compile(r" (?:maleate|oxalate|succinate|tartrate|medoxomil|hydrobromide|hydrochloride|hcl|besylate|besilate|sodium|"
                   r"potassium|calcium|magnesium|bisulfate|bisulphate|citrate|sulfate|sulphate|phosphate|erbumine|diethylamine|"
                   r"anhydrous|monohydrate|dihydrate|trihydrate|ip|bp|usp|mesylate|fumarate|acetate|nitrate)$")
# In these the mineral is the medicine, so what follows is not just a salt:
# "zinc oxide" and "zinc sulfate" must not both become "zinc".
MINERAL = re.compile(r"^(?:di|tri)?(?:sodium|potassium|calcium|magnesium|zinc|iron|ferrous|ferric|aluminium|ammonium|silver|copper|selenium)\b")
NAMED = {i for group in GROUPS.values() for i in group} | {"paracetamol"}


def canonical(ingredient):
    name = str(ingredient).strip().lower()
    if name in SYNONYMS:
        return SYNONYMS[name]
    if name in NAMED or MINERAL.search(name):
        return name
    while SALTS.search(name) and name not in SYNONYMS and name not in NAMED:
        name = SALTS.sub("", name)
    if name in SYNONYMS or name in NAMED:
        return SYNONYMS.get(name, name)
    # "diclofenac epolamine", "aspirin lysinate": a known medicine followed by something we don't list.
    words = name.split()
    for n in range(len(words) - 1, 0, -1):
        start = " ".join(words[:n])
        if start in SYNONYMS or start in NAMED:
            return SYNONYMS.get(start, start)
    return name


def ingredients_of(composition):
    """{plain name: (strength in mg or None, name as written)} for 'Aspirin (75mg), Clopidogrel (75mg)'."""
    found = {}
    for part in re.split(r",(?![^(]*\))|\s\+\s", str(composition or "")):
        for name in parse_ingredients(part):
            strength = re.search(r"(\d+(?:\.\d+)?)\s*mg\b", part, re.I)
            found[canonical(name)] = (float(strength.group(1)) if strength else None, name)
    return found


def contents_of(medicine):
    """Its ingredients; for an entry with none listed whose name is itself an ingredient ("Warfarin"), that one."""
    found = ingredients_of(medicine["composition"])
    if not found:
        found = {canonical(w): (None, w) for w in re.findall(r"[a-z-]{4,}", str(medicine["name"]).lower()) if canonical(w) in NAMED}
    return found


# Creams and drops mostly act where they are applied, so the class rules would
# cry wolf ("ketoconazole shampoo with simvastatin"). When in doubt a product
# counts as swallowed: a needless warning is better than a missing one.
ON_ONE_SPOT = re.compile(r"\b(eye|ear|eye/ear|ophthalmic|opthalmic|ophth|otic|nasal|scalp|hair|vaginal|dental)\b", re.I)
SWALLOWED = re.compile(r"\b(tablets?|capsules?|syrup|suspension|soft ?gels?|softgels?|sugar free|oral|sachets?|granules?|lozenges?|"
                       r"injection|infusion|inhaler|respules?|rotacaps?|suppository|suppositories|elixir|paed\w*|pediatric|baby|infant|expectorant)\b", re.I)
SPREAD = re.compile(r"\b(cream|\w*gel|ointment|lotion|shampoo|soap|wash|face|dusting|mouth ?wash|gargle|foam|serum|liniment|paint|patch|spray|"
                    r"cleanser|scrub|bar|oil|roll ?on|emulgel)\b", re.I)
# These reach the whole body even through the skin or nose.
WHOLE_BODY = set(GROUPS["nitrate"] + GROUPS["opioid"] + GROUPS["benzo"])
ANTACIDS = {"calcium", "calcium carbonate", "aluminium hydroxide", "magnesium hydroxide", "magnesium trisilicate", "magaldrate", "sucralfate"}


def is_applied(name, ingredients, composition=""):
    in_percent = "%" in str(composition)
    if set(ingredients) & WHOLE_BODY and not (in_percent and SPREAD.search(name)):
        return False
    if ON_ONE_SPOT.search(name):
        return True
    if SWALLOWED.search(name):
        return False
    if set(ingredients) & ANTACIDS and not re.search(r"\b(cream|lotion|ointment|soap)\b", name, re.I):
        return False  # antacid "gel" is a drink
    if SPREAD.search(name):
        return True
    # A plain "drop" or "solution" is swallowed unless its strength is written in %, as eye and skin ones are.
    return in_percent and bool(re.search(r"\b(drops?|solution|liquid|powder)\b", name, re.I))


def _in(group, ingredients):
    return [i for i in ingredients if i in GROUPS[group]]


def _finding(rule_id, level, medicines, ingredients, en, hi, source):
    return {"rule": rule_id, "level": level, "medicines": medicines, "ingredients": ingredients,
            "text": en, "text_hi": hi, "source": source}


def _low_aspirin(contents):
    """Low-dose aspirin is prescribed to protect the heart: ask, don't avoid."""
    return "aspirin" in contents and (contents["aspirin"][0] or 999) <= 150


def _pair(a, b):
    """Every problem between two medicines."""
    names = [a["name"], b["name"]]
    ia, ib = a["contents"], b["contents"]
    applied = a["applied"] or b["applied"]
    out = []
    for name in sorted(set(ia) & set(ib)):
        if name == "paracetamol":
            out.append(_finding("paracetamol", "avoid", names, [name],
                                "Both contain paracetamol. Taking both can easily become an overdose, which damages the liver.",
                                "दोनों में paracetamol है। दोनों लेने से आसानी से ज़्यादा खुराक हो सकती है, जिससे लिवर खराब होता है।", PARACETAMOL_SOURCE))
            continue
        # Use the words on the strip: someone taking escitalopram must not read "citalopram".
        one, two = (SALTS.sub("", c[name][1]) for c in (ia, ib))
        # Twice the same painkiller is as risky as two different ones.
        level = "avoid" if name in GROUPS["nsaid"] and not applied and not (_low_aspirin(ia) or _low_aspirin(ib)) else "doctor"
        out.append(_finding("same", level, names, [name],
                            f"Both contain {one}, so you may be getting a double dose." if one == two else
                            f"{one.capitalize()} and {two} are forms of the same medicine, so you may be getting a double dose.",
                            f"दोनों में {one} है, इसलिए दोगुनी खुराक हो सकती है।" if one == two else
                            f"{one.capitalize()} और {two} एक ही दवा के रूप हैं, इसलिए दोगुनी खुराक हो सकती है।", ""))
    if applied:
        return out
    for rule_id, g1, g2, level, en, hi, source in RULES:
        hits = [(x, y) for x, y in [*((x, y) for x in _in(g1, ia) for y in _in(g2, ib)),
                                    *((x, y) for y in _in(g2, ia) for x in _in(g1, ib))] if x != y]
        low = _low_aspirin(ia) or _low_aspirin(ib)
        if low and rule_id == "antiplatelet_nsaid":
            # Doctors prescribe this pair on purpose after heart attacks; other painkillers still count.
            hits = [h for h in hits if "aspirin" not in h]
        if not hits:
            continue
        if rule_id == "two_nsaids" and low and all("aspirin" in pair for pair in hits):
            level = "doctor"
        if rule_id == "kidney_water" and any(f["rule"] == "kidney" for f in out):
            continue
        out.append(_finding(rule_id, level, names, list(dict.fromkeys(i for pair in hits for i in pair)), en, hi, source))
    return out


def _describe(m):
    contents = contents_of(m)
    # `maybe`: ingredients similar products have but this entry doesn't list.
    maybe = {canonical(i): (None, i) for i in m.get("maybe", ()) if canonical(i) not in contents}
    return {"name": m["name"], "contents": contents, "maybe": maybe, "applied": is_applied(m["name"], contents, m["composition"])}


def check(medicines):
    """`medicines`: [{"name", "composition", "maybe" (optional)}]. Returns the clashes, most serious first."""
    known = [_describe(m) for m in medicines]
    found = []
    for n, a in enumerate(known):
        for b in known[n + 1:]:
            sure = _pair(a, b)
            found += sure
            if not (a["maybe"] or b["maybe"]) or a["applied"] or b["applied"]:
                continue
            fuller = [{**m, "contents": {**m["contents"], **m["maybe"]}} for m in (a, b)]
            seen = {(f["rule"], *f["ingredients"]) for f in sure} | {f["rule"] for f in sure if f["rule"] != "same"}
            for f in _pair(*fuller):
                if f["rule"] in seen or (f["rule"], *f["ingredients"]) in seen:
                    continue
                guessed = [(m["name"], m["maybe"][i][1]) for m in (a, b) for i in f["ingredients"] if i in m["maybe"]]
                who, what = guessed[0]
                f["maybe"] = True
                f["level"] = "timing" if f["level"] == "timing" else "doctor"
                f["text"] = f"Our list may be missing an ingredient: similar products to {who} also contain {what}. Check the pack. If yours does: {f['text']}"
                f["text_hi"] = f"हमारी सूची में एक सामग्री छूटी हो सकती है: {who} जैसी दूसरी दवाओं में {what} भी होता है। पैकेट देखें। अगर आपकी दवा में है तो: {f['text_hi']}"
                found.append(f)
    return sorted(found, key=lambda f: LEVELS.index(f["level"]))


def known_for(name, composition):
    """What this one medicine is known to clash with, for its page."""
    contents = contents_of({"name": name, "composition": composition})
    if is_applied(name, contents, composition):
        return []
    out = []
    if "paracetamol" in contents:
        out.append({"level": "avoid", "with": "any other medicine that contains paracetamol, including cold and flu tablets",
                    "with_hi": "paracetamol वाली कोई भी दूसरी दवा, सर्दी-ज़ुकाम की गोलियाँ भी",
                    "text": "Taking both can easily become an overdose, which damages the liver.",
                    "text_hi": "दोनों लेने से आसानी से ज़्यादा खुराक हो सकती है, जिससे लिवर खराब होता है।", "source": PARACETAMOL_SOURCE})
    for _, g1, g2, level, en, hi, source in RULES:
        for mine, other in dict.fromkeys(((g1, g2), (g2, g1))):
            if [i for i in _in(mine, contents) if not (i == "aspirin" and _low_aspirin(contents) and mine == "nsaid" and other == "antiplatelet")]:
                out.append({"level": level, "with": LABELS[other][0], "with_hi": LABELS[other][1],
                            "text": en, "text_hi": hi, "source": source})
    return sorted(out, key=lambda f: LEVELS.index(f["level"]))
