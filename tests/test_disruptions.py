"""IDFM's whole-network disruption feed (app/data/prim.py parse_disruptions)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from app.data.prim import FeedError, PrimClient, parse_disruptions

NOW = datetime(2026, 12, 23, 20, 30, tzinfo=UTC)  # 21:30 in Paris
TONIGHT = ("20261223T210000", "20261223T220000")


def _d(i: str, title: str, message: str = "", **kw: Any) -> dict[str, Any]:
    begin, end = kw.pop("period", TONIGHT)
    base = {"id": i, "title": title, "message": message, "cause": "PERTURBATION"}
    return {
        **base,
        "severity": "PERTURBEE",
        "applicationPeriods": [{"begin": begin, "end": end}],
        **kw,
    }


def _feed(
    *disruptions: dict[str, Any], stop_only: tuple[str, ...] = (), updated: str = ""
) -> dict[str, Any]:
    ids = [d["id"] for d in disruptions]
    return {
        "lastUpdatedDate": updated or "2026-12-23T20:29:05.351Z",
        "disruptions": list(disruptions),
        "lines": [
            {
                "id": "line:IDFM:C01743",
                "impactedObjects": [
                    {"type": "stop_point", "disruptionIds": ids},
                    {"type": "line", "disruptionIds": [i for i in ids if i not in stop_only]},
                ],
            }
        ],
    }


def test_active_message_is_plain_text() -> None:
    feed = _feed(
        _d(
            "a",
            "RER B: Interruption Antony <> Le Guichet",
            "<p>Trafic tr&#232;s perturb&#233; .</p>",
        )
    )
    assert parse_disruptions(feed, "C01743", NOW) == [
        "RER B: Interruption Antony - Le Guichet. Trafic très perturbé."
    ]


@pytest.mark.parametrize(
    "d",
    [
        _d("a", "Travaux", "x", period=("20270110T044500", "20270110T120000")),  # not started
        _d("a", "Malaise voyageur", "x", period=("20261223T202000", "20261223T205900")),  # over
        _d("a", "Nouvel An", "x", severity="INFORMATION"),
        _d("a", "Panne d'un ascenseur", "x"),
        _d("a", "Panne", "x", tags=["Ascenseur"]),
    ],
)
def test_messages_that_disturb_nothing_now(d: dict[str, Any]) -> None:
    assert parse_disruptions(_feed(d), "C01743", NOW) == []


def test_most_serious_first() -> None:
    feed = _feed(
        _d("stop", "Station fermée", "", severity="BLOQUANTE"),
        _d("works", "Travaux du soir", "", cause="TRAVAUX"),
        _d("incident", "Incident", ""),
        _d("cut", "Trafic interrompu", "", severity="BLOQUANTE"),
        stop_only=("stop",),
    )
    got = parse_disruptions(feed, "C01743", NOW)
    assert got == ["Trafic interrompu", "Incident", "Travaux du soir", "Station fermée"]


def test_line_without_messages() -> None:
    assert parse_disruptions(_feed(_d("a", "Incident")), "C01371", NOW) == []


@pytest.mark.parametrize("payload", [{}, {"disruptions": [], "lines": []}, {"disruptions": None}])
def test_unexpected_structure_is_a_feed_error(payload: dict[str, Any]) -> None:
    with pytest.raises(FeedError):
        parse_disruptions(payload, "C01743", NOW)


def test_old_feed_never_says_all_is_well() -> None:
    with pytest.raises(FeedError, match="out of date"):
        parse_disruptions(_feed(updated="2026-12-23T18:00:00.000Z"), "C01743", NOW)


def test_long_message_ends_at_a_sentence() -> None:
    feed = _feed(_d("a", "RER A", "Certains trains ne circulent pas aujourd'hui. " * 20))
    text = parse_disruptions(feed, "C01743", NOW)[0]
    assert len(text) <= 350 and text.endswith("aujourd'hui.")


def test_one_request_serves_every_line(monkeypatch: pytest.MonkeyPatch) -> None:
    client, asked = PrimClient("key"), []

    def get(path: str, params: dict[str, str], ttl: int | None = None) -> Any:
        asked.append((path, params, ttl))
        now = datetime.now(UTC)
        return now, _feed(updated=now.isoformat())

    monkeypatch.setattr(client, "_get", get)
    assert client.traffic("C01743").messages == client.traffic("C01371").messages == []
    assert set(map(str, asked)) == {str(("disruptions_bulk/disruptions/v2", {}, 300))}
