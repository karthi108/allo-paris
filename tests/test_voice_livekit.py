"""Web voice (D-029): LiveKit token format, signature, daily cap, endpoint off by default."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta

from app.voice.livekit import VoiceGate, make_token, new_session


def _part(seg: str) -> dict[str, object]:
    pad = "=" * (-len(seg) % 4)
    data: dict[str, object] = json.loads(base64.urlsafe_b64decode(seg + pad))
    return data


def test_token_is_hs256_signed_with_the_secret_and_has_the_room_grant() -> None:
    tok = make_token("APIkey", "s3cret", "allo-abc", "web-1", {"allo.lang": "en"}, now=1000)
    head, body, sig = tok.split(".")
    assert _part(head) == {"alg": "HS256", "typ": "JWT"}
    claims = _part(body)
    assert claims["iss"] == "APIkey" and claims["sub"] == "web-1"
    assert claims["nbf"] == 1000 and claims["exp"] == 1600
    assert claims["video"] == {
        "room": "allo-abc",
        "roomJoin": True,
        "canPublish": True,
        "canSubscribe": True,
    }
    assert claims["attributes"] == {"allo.lang": "en"}
    expected = hmac.new(b"s3cret", f"{head}.{body}".encode(), hashlib.sha256).digest()
    assert base64.urlsafe_b64decode(sig + "=" * (-len(sig) % 4)) == expected


def test_new_session_uses_random_names_and_a_known_language() -> None:
    a, b = new_session("k", "s", "de"), new_session("k", "s", "fr")
    assert a["room"] != b["room"] and a["room"].startswith("allo-")
    assert _part(a["token"].split(".")[1])["attributes"] == {"allo.lang": "fr"}


def test_gate_caps_sessions_per_day_and_resets() -> None:
    gate = VoiceGate(2)
    day = datetime(2026, 12, 20, 10, tzinfo=UTC)
    assert gate.take(day) and gate.take(day) and not gate.take(day)
    assert gate.take(day + timedelta(days=1))


def test_voice_endpoint_is_off_unless_enabled() -> None:
    import asyncio

    import pytest
    from fastapi import HTTPException
    from starlette.requests import Request

    from app.api import main

    if main.VOICE_READY:  # a developer's .env may enable it; nothing to assert then
        return
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/voice/token",
        "headers": [],
        "client": ("127.0.0.1", 1),
    }
    with pytest.raises(HTTPException) as err:
        asyncio.run(main.api_voice_token(Request(scope)))
    assert err.value.status_code == 404
