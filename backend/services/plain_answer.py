"""Answers from the catalogue alone, for when the AI can't be reached.

They cover only what the data holds: what a medicine is for, what is in it,
its side effects, and known clashes between the medicines named.
"""

import re

HINDI = re.compile(r"[\u0900-\u097F]")
MAX_LISTED = 6


def _few(text):
    # Commas inside brackets belong to one term.
    parts = [p.strip() for p in re.split(r",\s*(?![^(]*\))", text or "") if p.strip()]
    return ", ".join(parts[:MAX_LISTED])


def mixing(clashes, checked, hi=False):
    """What our fixed list says about taking these together. Shown above AI answers too: the AI
    has called a medicine "generally safe with the others" with nothing to back it.
    `checked` names every medicine that was compared, maybe fewer than the person named."""
    lines = []
    for c in clashes[:8]:
        a, b = c["medicines"]
        if c["level"] == "avoid":
            lines.append(f"**{a} और {b} साथ में न लें।** {c['text_hi']}" if hi else f"**Don’t take {a} and {b} together.** {c['text']}")
        elif c["level"] == "doctor":
            lines.append(f"**{a} और {b}: पहले डॉक्टर से पूछें।** {c['text_hi']}" if hi else f"**{a} and {b}: ask your doctor first.** {c['text']}")
        else:
            lines.append(f"**{a} और {b} अलग-अलग समय पर लें।** {c['text_hi']}" if hi else f"**Take {a} and {b} at different times.** {c['text']}")
    if clashes:
        lines.append("डॉक्टर की लिखी दवा अपने आप बंद न करें; उनसे या फ़ार्मासिस्ट से बात करें।" if hi else
                     "Don’t stop a prescribed medicine on your own; call your doctor or pharmacist.")
    elif len(checked) > 1:
        lines.append("हमारी छोटी सूची में इन दवाओं के बीच कोई टकराव दर्ज नहीं है, पर इसका मतलब यह नहीं कि साथ लेना सुरक्षित है। फ़ार्मासिस्ट से पूछ लें।" if hi else
                     "Our short list of clashes has none for these, but that doesn’t mean they are safe together. Please check with a pharmacist.")
    if len(checked) > 1:
        names = ", ".join(checked)
        lines.append(f"हमने सिर्फ़ इनकी जाँच की: {names}। आपने कोई और दवा लिखी है तो उसकी जाँच नहीं हुई।" if hi else
                     f"We checked only: {names}. If you named any other medicine, it was not checked.")
    return "\n".join(lines)


def write(medicines, clashes, checked, hi=False):
    """Markdown in English or Hindi, or "" if we know nothing useful."""
    if not medicines and not clashes:
        return ""
    lines = [mixing(clashes, checked, hi)] if clashes or len(checked) > 1 else []
    for m in medicines:
        lines.append(f"**{m['name']}**")
        contains = m.get("contains") or m["composition"] or ("जानकारी नहीं है" if hi else "not listed")
        if m.get("missing_ingredients"):
            contains += " और कम से कम एक और सामग्री; पैकेट देखें" if hi else " and at least one more ingredient; check the pack"
        rows = [("किस काम की", "Used for", _few(m["uses"])), ("सामग्री", "Contains", contains),
                ("दुष्प्रभाव", "Side effects", _few(m["side_effects"]))]
        lines += [f"- {h if hi else e}: {v}" for h, e, v in rows if v]
        if m.get("habit_forming"):
            lines.append("- इसकी लत लग सकती है; डॉक्टर के बताए अनुसार ही लें।" if hi else "- Habit forming: take only as prescribed.")
    lines.append("AI अभी उपलब्ध नहीं है, इसलिए यह जानकारी हमारी दवा सूची से है। खुराक, गर्भावस्था, बच्चों या बीमारी से जुड़े सवाल डॉक्टर या फ़ार्मासिस्ट से पूछें।" if hi else
                 "The AI isn’t available right now, so this comes straight from our medicine list. It can’t answer about doses, pregnancy, children or your health conditions; please ask a doctor or pharmacist.")
    lines.append("किसी ने ज़्यादा दवा ले ली हो या बच्चे ने दवा खा ली हो, तो तुरंत 112 या AIIMS ज़हर केंद्र 1800 116 117 पर फ़ोन करें।" if hi else
                 "If someone has taken too much, or a child has swallowed a medicine, call 112 or the AIIMS Poison Centre on 1800 116 117 now.")
    return "\n".join(lines)
