"""Talks to the Allô Paris web API from the voice agent (D-029). Standard library only, so it
is tested in the main repo without LiveKit installed.

Answers are spoken, so the citation in brackets is removed before speech: the website shows
it, and the voice says the source in a short form instead.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any

API_URL = os.environ.get("ALLO_API_URL", "https://allo-paris.onrender.com").rstrip("/")
_CITATION = re.compile(r"\s*\((?:Source|Sources)\s*:?[^)]*\)", re.I)
_URL = re.compile(r"https?://\S+")
# "RER A" said aloud comes back from speech-to-text as one word: "RERA", "reera", "réheura",
# "réhéra" (synthetic test calls, 2026-12-22). "RER à Nation" (accented à) is left alone.
_RER = re.compile(r"\br[eé]+h?[eé]*u?r ?([a-e])\b", re.I)

FALLBACK = {
    "fr": "Désolé, je n'ai pas pu obtenir de réponse. Réessayez dans un instant.",
    "en": "Sorry, I could not get an answer. Please try again in a moment.",
}
GREETING = {
    "fr": "Bonjour, ici Allô Paris. Posez votre question : un métro, un trajet, un Vélib.",
    "en": "Hello, this is Allô Paris. Ask me about a metro, a route or a Vélib bike.",
}
GOODBYE = {
    "fr": "Le temps de l'appel est écoulé. Merci et à bientôt.",
    "en": "That's the end of the call time. Thank you, goodbye.",
}


def speakable(text: str) -> str:
    """The answer as it should be read aloud: no bracketed citation, no URL."""
    out = _URL.sub("", _CITATION.sub("", text))
    return re.sub(r"\s{2,}", " ", out).strip()


def heard(text: str) -> str:
    """The transcript with the RER line written the way the server expects it."""
    return _RER.sub(lambda m: f"RER {m.group(1).upper()}", text)


def ask(question: str, session: str, lang: str, timeout: float = 20.0) -> dict[str, Any]:
    """POST /api/ask, the same endpoint as the website: rules, AI agent and every check."""
    body = json.dumps({"q": question[:300], "session": session[:64], "lang": lang}).encode()
    req = urllib.request.Request(  # noqa: S310 (fixed https base from settings)
        f"{API_URL}/api/ask",
        data=body,
        headers={"content-type": "application/json", "user-agent": "allo-paris-voice/1"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        data: dict[str, Any] = json.load(resp)
    return data


def answer_text(question: str, session: str, lang: str) -> tuple[str, str]:
    """(text to speak, language the server answered in). Never raises: a failed call
    becomes a short spoken apology, so the caller is never left in silence."""
    try:
        data = ask(heard(question), session, lang)
    except Exception:  # noqa: BLE001 (network, timeout, HTTP error: all spoken the same)
        return FALLBACK.get(lang, FALLBACK["fr"]), lang
    new_lang = str(data.get("lang") or lang)
    text = speakable(str(data.get("answer") or ""))
    return (text or FALLBACK.get(new_lang, FALLBACK["fr"])), new_lang
