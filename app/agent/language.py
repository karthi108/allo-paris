"""Which language to answer in: explicit requests ("can you say that in English?") and a
caller who simply starts using the other language. Plain word lists, no model: it runs on
every turn, before the rules, and stays silent when the evidence is weak."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.data.stops import normalize

_NAMES = {"english": "en", "anglais": "en", "french": "fr", "francais": "fr"}
_NAME = r"(english|anglais|french|francais)"
_NEGATION = re.compile(r"\b(don t|dont|do not|not|no|cannot|can t|cant|ne|pas)\b")


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


# A request and nothing else: every word left around the language name is one of these
_FILLER = _words(
    """
    sorry can could you say that it this again please i want need would like to speak talk
    switch change the language do does is possible pardon excuse me ok okay yes no hello hi
    thanks thank we continue repeat tell answer reply respond in into now understand don t
    dont not only a bit but and translate cannot cant
    je j voudrais veux peux pouvez peut vous tu on parler parlez parle repetez repeter repete
    dire dites dis le la l ca cela encore svp s il te plait en merci bonjour oui non mais ne
    pas comprends repondre repondez reponds est ce que possible continuer continuez passer
    passez traduire traduisez traduis moi et langue
    """
)
# A request attached to a real question: "next RER A at Nation, in English please"
_INLINE = re.compile(
    r"\b(?:answer|reply|respond|speak|say|tell|repeat|reponds|repondez|parle|parlez|dis|dites)"
    rf"(?: \w+){{0,2}} (?:in|en) {_NAME}\b"
    rf"|\b(?:in|en) {_NAME} (?:please|svp|s il (?:vous|te) plait)\b"
)
# Wants to talk in the language from now on, not to hear the last answer again
_FROM_NOW = re.compile(
    r"\b(speak|talk|switch|change|continue|continuer|continuez|parler|parlez|parle|passer|passez)\b"
)

# Function words that belong to one language only and are in no station name (tested)
EN_WORDS = _words(
    """
    the is are what when where how my please can you to from at near next find there any does
    do it and for of which with need want get go i would could should this that
    """
)
FR_WORDS = _words(
    """
    prochain prochaine prochains quel quelle quels quelles quand comment je pour depuis une mon
    il sont combien trouve trouver puis peux aller avec dans svp plait faut voudrais veux
    cherche passe pourquoi
    """
)


@dataclass(frozen=True)
class LanguageRequest:
    lang: str
    only: bool  # nothing else was asked
    again: bool  # wants the last answer again, in this language


def requested(utterance: str) -> LanguageRequest | None:
    """An explicit language request, or None. "Is the form available in English?" is a
    question about a form, not a request."""
    text = normalize(utterance)
    named = re.search(rf"\b{_NAME}\b", text)
    if named is None:
        return None
    rest = [w for w in text.split() if w not in _NAMES]
    if all(w in _FILLER for w in rest):
        names = [_NAMES[w] for w in text.split() if w in _NAMES]
        lang = names[-1]
        if len(names) == 1 and _NEGATION.search(text):  # "I don't speak French"
            lang = "fr" if lang == "en" else "en"
        return LanguageRequest(lang, only=True, again=not _FROM_NOW.search(text))
    inline = _INLINE.search(text)
    if inline:
        return LanguageRequest(_NAMES[inline.group(1) or inline.group(2)], only=False, again=False)
    return None


def detect(utterance: str) -> str | None:
    """The language of a sentence, or None when unsure: at least two function words of one
    language and none of the other. Station names and short replies never switch anything."""
    words = set(normalize(utterance).split())
    en, fr = len(words & EN_WORDS), len(words & FR_WORDS)
    if en >= 2 and fr == 0:
        return "en"
    if fr >= 2 and en == 0:
        return "fr"
    return None
