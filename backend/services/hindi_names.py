"""Medicine names typed in Hindi script, for questions to the assistant.

The catalogue is in English letters. This covers the commonest brands and
every kind of medicine the clash rules know people ask about by name.
"""

import re

NAMES = {
    # brands
    "डोलो": "dolo", "क्रोसिन": "crocin", "कैलपोल": "calpol", "काल्पोल": "calpol", "कॉम्बिफ्लेम": "combiflam", "कोम्बिफ्लेम": "combiflam",
    "कॉम्बीफ्लेम": "combiflam", "कॉम्बिफ्लाम": "combiflam", "ब्रुफेन": "brufen", "वोवरान": "voveran", "वोवेरान": "voveran", "डिस्प्रिन": "disprin",
    "इकोस्प्रिन": "ecosprin", "एकोस्प्रिन": "ecosprin", "सेरिडॉन": "saridon", "सैरिडॉन": "saridon", "निमुलिड": "nimulid", "मेफ्टाल": "meftal", "ज़ीरोडोल": "zerodol",
    "जीरोडोल": "zerodol", "अल्ट्रासेट": "ultracet", "ओमेज़": "omez", "ओमेज": "omez", "पैन": "pan", "पैंटोसिड": "pantocid", "पैन्टोसिड": "pantocid",
    "एज़िथ्रल": "azithral", "एजिथ्रल": "azithral", "अज़िथ्रल": "azithral", "ऑगमेंटिन": "augmentin", "ऑगमेन्टिन": "augmentin", "मोंटेयर": "montair", "मोंटेर": "montair",
    "सिट्रिज़िन": "cetirizine", "सेट्रिज़िन": "cetirizine", "सेटिरिज़िन": "cetirizine", "टेल्मा": "telma", "थायरोनॉर्म": "thyronorm", "थाइरोनॉर्म": "thyronorm",
    "एल्ट्रोक्सिन": "eltroxin", "ग्लाइकोमेट": "glycomet", "अल्प्राक्स": "alprax", "वियाग्रा": "viagra", "सुहाग्रा": "suhagra", "मैनफोर्स": "manforce",
    "सोर्बिट्रेट": "sorbitrate", "क्लोपिलेट": "clopilet", "वार्फ": "warf", "एलेग्रा": "allegra", "एविल": "avil", "डोमस्टाल": "domstal",
    # ingredients
    "पैरासिटामोल": "paracetamol", "पेरासिटामोल": "paracetamol", "पैरासीटामोल": "paracetamol", "पेरासिटामॉल": "paracetamol", "पैरासिटामॉल": "paracetamol",
    "आइबुप्रोफेन": "ibuprofen", "इबुप्रोफेन": "ibuprofen", "आईबुप्रोफेन": "ibuprofen", "एस्पिरिन": "aspirin", "एस्प्रिन": "aspirin", "डाइक्लोफेनाक": "diclofenac",
    "डिक्लोफेनाक": "diclofenac", "एसिक्लोफेनाक": "aceclofenac", "एसेक्लोफेनाक": "aceclofenac", "निमेसुलाइड": "nimesulide", "नेप्रोक्सेन": "naproxen",
    "वारफारिन": "warfarin", "वार्फरिन": "warfarin", "मेथोट्रेक्सेट": "methotrexate", "ट्रामाडोल": "tramadol", "कोडीन": "codeine", "अल्प्राजोलम": "alprazolam",
    "अल्प्राज़ोलम": "alprazolam", "क्लोनाज़ेपाम": "clonazepam", "क्लोनाजेपाम": "clonazepam", "सिल्डेनाफिल": "sildenafil", "टाडालाफिल": "tadalafil",
    "नाइट्रोग्लिसरीन": "nitroglycerin", "एटोरवास्टेटिन": "atorvastatin", "सिम्वास्टेटिन": "simvastatin", "क्लैरिथ्रोमाइसिन": "clarithromycin",
    "एरिथ्रोमाइसिन": "erythromycin", "एज़िथ्रोमाइसिन": "azithromycin", "एजिथ्रोमाइसिन": "azithromycin", "क्लोपिडोग्रेल": "clopidogrel", "ओमेप्राज़ोल": "omeprazole",
    "ओमेप्राजोल": "omeprazole", "एसोमेप्राज़ोल": "esomeprazole", "पैंटोप्राज़ोल": "pantoprazole", "पैंटोप्राजोल": "pantoprazole", "टेल्मिसार्टन": "telmisartan",
    "लोसार्टन": "losartan", "रामिप्रिल": "ramipril", "सिप्रोफ्लोक्सासिन": "ciprofloxacin", "लेवोफ्लोक्सासिन": "levofloxacin", "डॉक्सीसाइक्लिन": "doxycycline",
    "मेट्रोनिडाज़ोल": "metronidazole", "मेट्रोनिडाजोल": "metronidazole", "फ्लुकोनाज़ोल": "fluconazole", "फ्लुकोनाजोल": "fluconazole", "थायरोक्सिन": "thyroxine",
    "थाइरॉक्सिन": "thyroxine", "डोमपेरिडोन": "domperidone", "लिथियम": "lithium", "टिज़ानिडिन": "tizanidine", "टिज़ैनिडाइन": "tizanidine", "मेटफॉर्मिन": "metformin",
    "कैल्शियम": "calcium", "आयरन": "iron", "ज़िंक": "zinc", "एस्सिटालोप्राम": "escitalopram", "एस्सिटालोप्रम": "escitalopram", "सर्ट्रालिन": "sertraline",
    "एमोक्सिसिलिन": "amoxycillin", "अमोक्सिसिलिन": "amoxycillin",
}


def _plain(word):
    # Nukta dots and the half-moon vowel are typed differently by every keyboard.
    return re.sub("\u093c", "", word.replace("ज़", "ज").replace("फ़", "फ").replace("ड़", "ड"))


TABLE = {_plain(k): v for k, v in NAMES.items() if v}
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def to_english(text):
    """The same text with the medicine names we know in English letters."""
    text = str(text).translate(DIGITS)
    return re.sub(r"[\u0900-\u097F]+", lambda m: f" {TABLE[_plain(m.group())]} " if _plain(m.group()) in TABLE else m.group(), text)
