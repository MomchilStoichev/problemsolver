"""The routing bot: reads a report's description and guesses the problem type,
and so the service that must handle it ("спукана тръба, няма вода" -> ВиК).

Plain Python, no SQL and no outside service: each problem type has word
beginnings (stems) and the type with the most matching words wins.
"""

import re

from .catalog import CATEGORIES, SERVICES

# Word beginnings for each problem type. A word matches when it starts with
# one of them, so "тръба", "тръбата" and "тръби" all match "тръб".
# Weight 2 = a very clear word for that problem.
KEYWORDS = {
    "water": {
        "вод": 2,
        "тръб": 2,
        "водопровод": 2,
        "вик": 2,
        "спукан": 1,
        "тече": 1,
        "теч": 1,
        "изтич": 1,
        "налягане": 1,
        "хидрант": 2,
        "чешм": 1,
        "канализ": 2,
        "шахт": 1,
    },
    "power": {
        "ток": 2,
        "електр": 2,
        "ерп": 2,
        "енерго": 2,
        "кабел": 1,
        "жиц": 1,
        "трафопост": 2,
        "напрежение": 1,
        "прекъсн": 1,
    },
    "flood": {
        "наводн": 3,
        "залят": 2,
        "залив": 2,
        "порой": 2,
        "валеж": 1,
        "дъжд": 1,
        "локв": 1,
        "потоп": 2,
    },
    "ice": {
        "лед": 2,
        "заледен": 3,
        "поледиц": 3,
        "хлъзга": 2,
        "сняг": 2,
        "снеж": 2,
        "преспи": 2,
    },
    "branch": {
        "клон": 3,
        "дърв": 2,
        "дърво": 2,
        "паднал": 1,
        "падна": 1,
        "отчупен": 1,
        "корен": 1,
    },
    "pothole": {
        "дупк": 3,
        "асфалт": 2,
        "настилк": 2,
        "път": 1,
        "тротоар": 1,
        "бордюр": 1,
        "яма": 2,
        "пропад": 2,
    },
    "trash": {
        "боклук": 3,
        "смет": 2,
        "контейнер": 2,
        "отпадъ": 2,
        "кофа": 1,
        "кофи": 1,
        "воня": 1,
        "мирише": 1,
    },
    "grass": {
        "трев": 3,
        "окос": 2,
        "неокос": 3,
        "косен": 2,
        "храст": 2,
        "бурен": 2,
        "буренак": 2,
        "плевел": 2,
    },
}

_WORD = re.compile(r"[а-яa-z]+")


def _words(text):
    return _WORD.findall((text or "").lower().replace("ѝ", "и"))


def guess(text):
    """Return the best problem type for a description, or None if no word fits.

    The result is a dict: category, label, kind, service, service_name and
    words (the words that decided it).
    """
    words = _words(text)
    best, best_score, best_words = None, 0, []
    for category, stems in KEYWORDS.items():
        score, found = 0, []
        for word in words:
            weight = max(
                (w for stem, w in stems.items() if word.startswith(stem)), default=0
            )
            if weight:
                score += weight
                found.append(word)
        if score > best_score:  # ties keep the earlier (urgent) type
            best, best_score, best_words = category, score, found
    if best is None:
        return None
    info = CATEGORIES[best]
    return {
        "category": best,
        "label": info["label"],
        "kind": info["kind"],
        "service": info["service"],
        "service_name": SERVICES[info["service"]],
        "words": list(dict.fromkeys(best_words)),
    }
