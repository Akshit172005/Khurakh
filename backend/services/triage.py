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


def check(message):
    """'self_harm', 'poison', 'emergency' or None."""
    text = str(message or "").replace("’", "'")
    if SELF_HARM.search(text):
        return "self_harm"
    if ASKING_ABOUT.search(text) and not HAPPENING.search(text):
        return None
    if POISON.search(text):
        return "poison"
    if MEDICAL.search(text):
        return "emergency"
    return None
