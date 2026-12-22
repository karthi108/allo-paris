"""Voice agent helper (voice_agent/allo_client.py): spoken text and safe failures, no network."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "voice_agent"))
import allo_client  # noqa: E402


def test_citation_and_urls_are_not_read_aloud() -> None:
    text = (
        "La médiation est gratuite. (Source : Service Public / DILA, mise à jour le "
        "16/11/2026) Voir https://www.service-public.fr/x"
    )
    assert allo_client.speakable(text) == "La médiation est gratuite. Voir"


def test_answer_uses_the_server_answer_and_language(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake(q: str, s: str, lang: str, timeout: float = 20.0) -> dict[str, Any]:
        assert s == "allo-room1"
        return {"answer": "Line 4 in 3 minutes. (Source: IDFM)", "lang": "en"}

    monkeypatch.setattr(allo_client, "ask", fake)
    assert allo_client.answer_text("next 4", "allo-room1", "fr") == ("Line 4 in 3 minutes.", "en")


def test_network_failure_becomes_a_spoken_apology(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*a: object, **k: object) -> dict[str, Any]:
        raise TimeoutError

    monkeypatch.setattr(allo_client, "ask", broken)
    text, lang = allo_client.answer_text("prochain métro", "allo-x", "fr")
    assert text == allo_client.FALLBACK["fr"] and lang == "fr"


def test_empty_answer_is_never_silence(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(allo_client, "ask", lambda *a, **k: {"answer": "", "lang": "fr"})
    assert allo_client.answer_text("?", "allo-x", "fr")[0] == allo_client.FALLBACK["fr"]


@pytest.mark.parametrize(
    ("said", "fixed"),
    [
        ("Prochain réhéra à Châtelet.", "Prochain RER A à Châtelet."),
        ("Prochain réheura à Nation", "Prochain RER A à Nation"),
        ("When is the next RERA at Chatelet?", "When is the next RER A at Chatelet?"),
        ("Prochain reerb à Nation", "Prochain RER B à Nation"),
        ("prochain RER à Nation", "prochain RER à Nation"),
        ("le RER est en retard", "le RER est en retard"),
        ("near the river, here and there", "near the river, here and there"),
    ],
)
def test_misheard_rer_line(said: str, fixed: str) -> None:
    assert allo_client.heard(said) == fixed
