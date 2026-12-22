"""Changing language in the middle of a conversation (app/agent/language.py and Dialog)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.agent.dialog import CallState, Dialog
from app.agent.language import EN_WORDS, FR_WORDS, detect, requested
from app.data.stops import StopIndex, normalize
from tests.conftest import FakeSource

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("q", "lang", "again"),
    [
        ("English", "en", True),
        ("In English please", "en", True),
        ("Sorry, can you say that in English?", "en", True),
        ("Could you repeat it in English, please", "en", True),
        ("Do you speak English?", "en", False),
        ("I don't speak French", "en", True),
        ("Je ne parle pas anglais", "fr", False),
        ("Vous pouvez répéter en français s'il vous plaît ?", "fr", True),
        ("Parlez-vous français ?", "fr", False),
        ("switch to French", "fr", False),
        ("anglais", "en", True),
    ],
)
def test_a_language_request_alone(q: str, lang: str, again: bool) -> None:
    r = requested(q)
    assert r is not None and r.only
    assert r.lang == lang
    if "speak French" not in q:
        assert r.again is again


@pytest.mark.parametrize(
    ("q", "lang"),
    [
        ("next RER A at Nation in English please", "en"),
        ("prochain RER A à Nation, en anglais s'il vous plaît", "en"),
        ("réponds-moi en français : next metro 1 at Nation", "fr"),
    ],
)
def test_a_language_request_with_a_question(q: str, lang: str) -> None:
    r = requested(q)
    assert r is not None and not r.only and r.lang == lang


@pytest.mark.parametrize(
    "q",
    [
        "le formulaire est-il disponible en anglais ?",
        "Is the form available in French?",
        "prochain RER A à Châtelet",
        "sorry can you say that again",
        "",
    ],
)
def test_not_a_language_request(q: str) -> None:
    assert requested(q) is None


@pytest.mark.parametrize(
    ("q", "lang"),
    [
        ("When is the next train at Gare de l'Est?", "en"),
        ("C'est quand le prochain métro à Nation ?", "fr"),
        ("RER A Châtelet", None),
        ("Gare du Nord", None),
        ("yes", None),
        ("Vélib near Bastille", None),
    ],
)
def test_detect(q: str, lang: str | None) -> None:
    assert detect(q) == lang


def test_no_station_name_can_switch_the_language() -> None:
    index = StopIndex.load(ROOT / "eval" / "data" / "stops_snapshot.json")
    words = {w for a in index.areas for w in normalize(a.name).split()}
    assert words & (EN_WORDS | FR_WORDS) == set()


def test_say_that_in_english_repeats_the_last_answer(index: StopIndex, source: FakeSource) -> None:
    d, state = Dialog(index, source), CallState(lang="fr")
    first = d.handle("ligne 4 Château Rouge", state)
    assert "Direction" in first.text
    again = d.handle("Sorry, can you say that in English?", state)
    assert state.lang == "en"
    assert "Towards Bagneux - Lucie Aubrac: 2 minutes" in again.text


def test_the_repeated_answer_keeps_its_context(index: StopIndex, source: FakeSource) -> None:
    # "ligne 4" answered a question about the station: the repeat must not ask again
    d, state = Dialog(index, source), CallState(lang="fr")
    assert d.handle("Gare du Nord", state).intent == "clarify_line"
    d.handle("ligne 4", state)
    again = d.handle("in English please", state)
    assert again.intent == "next_departure" and "Gare du Nord" in again.text


def test_language_request_first_or_from_now_on(index: StopIndex, source: FakeSource) -> None:
    d, state = Dialog(index, source), CallState(lang="fr")
    assert d.handle("English please", state).intent == "switch_language"
    assert state.lang == "en"
    assert "Towards" in d.handle("line 4 at Château Rouge", state).text
    assert d.handle("Parlez français", state).intent == "switch_language"
    assert state.lang == "fr"


def test_starting_to_speak_english_switches(index: StopIndex, source: FakeSource) -> None:
    d, state = Dialog(index, source), CallState(lang="fr")
    d.handle("ligne 4 Château Rouge", state)
    reply = d.handle("when is the next line 4 at Château Rouge", state)
    assert state.lang == "en" and "Towards" in reply.text
    d.handle("line 4 Château Rouge", state)  # no evidence either way: stays in English
    assert state.lang == "en"
