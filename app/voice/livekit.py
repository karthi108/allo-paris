"""Web voice (D-029): access tokens for LiveKit Cloud rooms, plain Python, no dependency.

A token is a JWT signed with the LiveKit API secret, HS256 (as LiveKit's own Python SDK,
livekit-api access_token.py, read 2026-12-20). Claims follow LiveKit's token reference:
iss = API key, sub = identity, nbf / exp, video = room grant, attributes = participant
attributes the agent reads (here only the language). Identity and room name are random:
LiveKit's docs say not to put personal data in them.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

TOKEN_TTL_SECONDS = 10 * 60  # only needed to join; the agent ends the call itself


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def make_token(
    api_key: str,
    api_secret: str,
    room: str,
    identity: str,
    attributes: dict[str, str] | None = None,
    ttl: int = TOKEN_TTL_SECONDS,
    now: int | None = None,
) -> str:
    """Join token for one room: can publish (microphone) and subscribe (agent voice)."""
    t = int(time.time()) if now is None else now
    claims: dict[str, Any] = {
        "iss": api_key,
        "sub": identity,
        "nbf": t,
        "exp": t + ttl,
        "video": {"room": room, "roomJoin": True, "canPublish": True, "canSubscribe": True},
    }
    if attributes:
        claims["attributes"] = attributes
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = _b64(json.dumps(claims, separators=(",", ":")).encode())
    signing = f"{header}.{body}".encode()
    sig = _b64(hmac.new(api_secret.encode(), signing, hashlib.sha256).digest())
    return f"{header}.{body}.{sig}"


@dataclass
class VoiceGate:
    """Daily cap on voice sessions (in memory, resets each UTC day): the LiveKit free plan
    has a small speech credit, so a public button must not be able to drain it."""

    daily_sessions: int
    _day: str = ""
    _used: int = 0

    def __post_init__(self) -> None:
        self._lock = threading.Lock()

    def take(self, now: datetime | None = None) -> bool:
        day = (now or datetime.now(UTC)).date().isoformat()
        with self._lock:
            if day != self._day:
                self._day, self._used = day, 0
            if self._used >= self.daily_sessions:
                return False
            self._used += 1
            return True

    @property
    def used_today(self) -> int:
        return self._used


def new_session(api_key: str, api_secret: str, lang: str) -> dict[str, str]:
    """A fresh random room and identity, and the token to join it."""
    room = "allo-" + secrets.token_hex(6)
    identity = "web-" + secrets.token_hex(6)
    lang = lang if lang in ("fr", "en") else "fr"
    token = make_token(api_key, api_secret, room, identity, {"allo.lang": lang})
    return {"room": room, "identity": identity, "token": token}
