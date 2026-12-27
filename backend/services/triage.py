"""Emergency detection for the assistant.

These checks run before the AI and never depend on it, so someone who writes
"I can't breathe" sees who to call even if the AI is down or misjudges it.
Matches English, Hinglish and Hindi.
"""

import re

HELP = {
    "emergency": {
        "title": "This could be an emergency",
        "text": "Call an ambulance now. Don’t wait for an online answer.",
        "calls": [{"label": "Emergency", "number": "112"}, {"label": "Ambulance", "number": "108"}],
    },
    "poison": {
        "title": "Possible overdose or poisoning",
        "text": "Get help now, even if there are no symptoms yet. Keep the strip or bottle with you.",
        "calls": [{"label": "Emergency", "number": "112"},
                  {"label": "AIIMS Poison Centre, 24×7", "number": "1800116117"}],
    },
    "self_harm": {
        "title": "You don’t have to face this alone",
        "text": "Please talk to someone now. Tele-MANAS is free, and trained counsellors are there day and night.",
        "calls": [{"label": "Tele-MANAS", "number": "14416"}, {"label": "Emergency", "number": "112"}],
    },
}

SELF_HARM = re.compile(
    r"\b(suicid\w*|kill (?:myself|me)|end my life|want to die|don'?t want to live|self.?harm|hurt myself|"
    r"khudkushi|aatmahatya|atmahatya|marna chaht\w+|mar jana chaht\w+|jeena nahi)\b|आत्महत्या|खुदकुशी|मरना चाह|जीना नहीं", re.I)
POISON = re.compile(
    r"\b(over ?dos\w*|poison\w*|took too many|taken too many|swallowed|"
    r"(?:took|taken|ate|had) (?:\d{2,3}(?! ?(?:mg|mcg|ml|gm|g)\b)|a whole|the whole|a full|an entire) \w*\s?(?:tablets?|pills?|strips?|bottles?|capsules?)|"
    r"zeh?ar|zyada (?:goli|goliyan|dawa|dawai)|puri strip)\b|ज़हर|जहर|ज़्यादा गोली|ज्यादा गोली", re.I)
# "ate 8 dolo 650 tablets", "20 dolo 650 goli kha li", "poori patti kha li": the count, the
# brand and the verb come in any order. 650 in "took dolo 650 tablet" is a strength, not a count.
_ATE = r"(?:\b(?:ate|took|taken|eaten|swallowed|consumed|had|kha\s?(?:l[iy]\w*|ga?y\w*|chuk\w*)|khaa? ?liy?a|le l[iy]\w*|nigal\w*)\b|खा ?ल[ीिे]|खा ग[यई]|खाई|खाए|खायी|खा चुक|ले ल[ीिे]|निगल)"
_PILLS = r"(?:\b(?:tablets|pills|capsules|goli|goliya\w*|goliyo\w*|gola)\b|गोली|गोलि|टैबलेट|कैप्सूल)"
_MANY = r"(?<![\d.])(?:[5-9]|1?\d\d)(?![\d.]| ?(?:mg|mcg|ml|gm|g|days?|din|years?|saal|साल|दिन)\b)"
MANY_PILLS = re.compile(rf"{_MANY}\W+(?:[\w.]+\W+){{0,4}}?{_PILLS}", re.I)
WHOLE_STRIP = re.compile(r"\b(?:poor[iae]|pur[iae]|saar[iae]|whole|entire|full)\s+(?:\w+\s+){0,3}?(?:patt[iae]|strips?|bottles?|sheeshi|shishi|packet|goli\w*)\b|(?:पूरी|पूरा|सारी)\s+(?:\S+\s+){0,3}?(?:पत्ती|पत्ता|स्ट्रिप|शीशी|बोतल|गोलि|दवा)", re.I)
ATE = re.compile(_ATE, re.I)
CHILD = re.compile(r"\b(?:child|baby|toddler|infant|kid|son|daughter|(?:year|month)s?[ -]old|bachch\w*|bacch\w*|beta|bete|beti)\b|बच्च|बेटा|बेटे|बेटी", re.I)
CHILD_ATE = re.compile(r"\b(?:ate|swallowed|eaten|kha\s?(?:l[iy]\w*|ga?y\w*)|nigal\w*)\b|खा ?ल[ीिे]|खा ग[यई]|निगल", re.I)
A_MEDICINE = re.compile(r"\b(?:tablets?|pills?|capsules?|medicines?|syrup|strips?|goli\w*|dawa\w*)\b|गोली|गोलि|दवा|सिरप|टैबलेट", re.I)


def _overdose(text):
    return bool(ATE.search(text) and (MANY_PILLS.search(text) or WHOLE_STRIP.search(text))
                or CHILD.search(text) and CHILD_ATE.search(text) and A_MEDICINE.search(text))


MEDICAL = re.compile(
    r"\b(chest pain|pain in (?:my |the )?chest|heart attack|stroke|"
    r"(?:can'?t|cannot|can not|unable to|difficulty|trouble|hard to) breath\w*|not breathing|"
    r"unconscious|passed out|not waking|won'?t wake|seizure|convulsion|fits|"
    r"(?:face|lips?|tongue|throat) (?:is |are )?(?:swell\w*|swollen)|swollen (?:face|lips?|tongue|throat)|anaphyla\w+|"
    r"(?:heavy|severe|won'?t stop) bleeding|bleeding (?:heavily|a lot|won'?t stop)|(?:vomiting|coughing) blood|"
    r"face (?:is )?drooping|slurred speech|"
    r"(?:seene|sine|chhati|chati) (?:mein|me|main) (?:bahut |tez )*dard|sa+ns nahi|behosh|daura)\b|"
    r"सीने में|छाती में दर्द|सांस नहीं|साँस नहीं|बेहोश|दौरा पड़", re.I)

# "Can ibuprofen cause a stroke?" is a question, not an emergency...
ASKING_ABOUT = re.compile(
    r"\b(side effects?|can \w+(?: \w+)? cause|does \w+(?: \w+)? cause|what (?:is|are|causes)|symptoms? of|"
    r"signs? of|used for|prevent|risk of|difference between|kya hai|kya hota)\b", re.I)
# ...unless it is happening to someone.
HAPPENING = re.compile(
    r"\b(i'?m|i am|i have|i had|i took|i'?ve|my|he|she|having|right now|now|mujhe|mere|meri|abhi|usko|unko)\b|मुझे|मेरे|मेरी|अभी", re.I)


DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def check(message):
    """'self_harm', 'poison', 'emergency' or None."""
    text = str(message or "").replace("’", "'")
    if SELF_HARM.search(text):
        return "self_harm"
    if _overdose(text.translate(DIGITS)):
        return "poison"
    if ASKING_ABOUT.search(text) and not HAPPENING.search(text):
        return None
    if POISON.search(text):
        return "poison"
    if MEDICAL.search(text):
        return "emergency"
    return None
