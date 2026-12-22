"""Allô Paris voice agent (D-029), for LiveKit Cloud.

LiveKit handles listening, turn detection and speaking; Allô Paris handles answering. When a
user turn completes, the agent sends the text to the Allô Paris web API (rules, AI agent,
grounding guard, support check), speaks the answer, and stops LiveKit's own reply
(StopResponse), so no number reaches the caller without the Allô Paris checks.

Models (LiveKit Inference, docs read 2026-12-20 and 2026-12-22): STT deepgram/nova-3 in
multilingual mode, so a caller can change language in the middle of a call; TTS
gradium/default with a French (Lilou) or English (Nora) voice, following the answer's language.

    uv run agent.py dev      # local test against LiveKit Cloud
    lk agent create          # first deploy (LiveKit Cloud)
"""

from __future__ import annotations

import asyncio
import logging
import os
import time

from allo_client import GOODBYE, GREETING, answer_text
from livekit import agents, rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    TurnHandlingOptions,
    inference,
)
from livekit.agents.llm import ChatContext, ChatMessage, StopResponse

log = logging.getLogger("allo-voice")
MAX_SECONDS = int(os.environ.get("ALLO_VOICE_MAX_SECONDS", "180"))
VOICES = {"fr": "4iKxBtHBRzr1YOph", "en": "Tlp11Ya34Q22gf67"}  # Gradium Lilou, Nora
# Words the multilingual mode got wrong without help ("RER A" → "réheura"), 2026-12-22
KEYTERMS = ["RER A", "RER B", "RER C", "RER D", "RER E", "Vélib", "Châtelet", "Gare du Nord"]
# Never called (every turn ends with StopResponse); AgentSession examples always pass one
UNUSED_LLM = os.environ.get("ALLO_VOICE_LLM", "google/gemma-4-31b-it")
DEBUG_MIC = os.environ.get("ALLO_VOICE_DEBUG_MIC", "false").lower() == "true"


async def mic_level(track: rtc.Track) -> None:
    """Debug only: log the caller's peak mic level once a second (numbers, no audio kept)."""
    peak, frames = 0, 0
    async for ev in rtc.AudioStream(track):
        data = ev.frame.data
        peak = max(peak, max(data), -min(data))
        frames += 1
        if frames >= 100:  # 100 frames of 10 ms
            log.info("mic_peak %d of 32767", peak)
            peak, frames = 0, 0


class AlloParis(Agent):
    def __init__(self, room: str, lang: str) -> None:
        super().__init__(instructions="Relay only: answers come from the Allô Paris API.")
        self.room_name = room
        self.lang = lang
        self.turns: list[dict[str, float]] = []

    def follow_language(self, lang: str) -> None:
        """Read the answer with the voice of its own language."""
        if lang == self.lang or lang not in VOICES:
            return
        self.lang = lang
        if isinstance(self.session.tts, inference.TTS):
            self.session.tts.update_options(voice=VOICES[lang], language=lang)
        log.info("language %s", lang)

    async def on_user_turn_completed(self, turn_ctx: ChatContext, new_message: ChatMessage) -> None:
        text = (new_message.text_content or "").strip()
        if not text:
            raise StopResponse()
        t0 = time.perf_counter()
        reply, lang = await asyncio.to_thread(answer_text, text, self.room_name, self.lang)
        self.follow_language(lang)
        backend_ms = (time.perf_counter() - t0) * 1000
        self.turns.append({"backend_ms": backend_ms, "chars": float(len(reply))})
        # Text and timings only, no audio; the room name is random (no personal data)
        log.info("turn backend_ms=%.0f chars=%d lang=%s", backend_ms, len(reply), self.lang)
        self.session.say(reply)
        raise StopResponse()


server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    await ctx.connect()
    participant = await ctx.wait_for_participant()
    lang = participant.attributes.get("allo.lang", "fr")
    lang = lang if lang in VOICES else "fr"
    session = AgentSession(
        stt=inference.STT(
            model="deepgram/nova-3", language="multi", extra_kwargs={"keyterm": KEYTERMS}
        ),
        llm=inference.LLM(model=UNUSED_LLM),
        tts=inference.TTS(model="gradium/default", voice=VOICES[lang], language=lang),
        turn_handling=TurnHandlingOptions(turn_detection=inference.TurnDetector()),
    )
    # Debug trail for test calls: states and transcripts (text only, no audio)
    session.on("user_state_changed", lambda e: log.info("user_state %s", e.new_state))
    session.on("agent_state_changed", lambda e: log.info("agent_state %s", e.new_state))
    session.on(
        "user_input_transcribed",
        lambda e: log.info("heard final=%s text=%s", e.is_final, e.transcript),
    )
    session.on("error", lambda e: log.warning("session_error %s", e.error))
    if DEBUG_MIC:
        for pub in participant.track_publications.values():
            if pub.track and pub.kind == rtc.TrackKind.KIND_AUDIO:
                asyncio.create_task(mic_level(pub.track))

        def on_track(track: rtc.Track, *_: object) -> None:
            if track.kind == rtc.TrackKind.KIND_AUDIO:
                asyncio.create_task(mic_level(track))

        ctx.room.on("track_subscribed", on_track)
    agent = AlloParis(ctx.room.name, lang)
    await session.start(room=ctx.room, agent=agent)
    session.say(GREETING[lang])

    async def time_limit() -> None:
        await asyncio.sleep(MAX_SECONDS)
        session.say(GOODBYE.get(agent.lang, GOODBYE["fr"]))
        session.shutdown(drain=True)

    task = asyncio.create_task(time_limit())

    async def summary() -> None:
        task.cancel()
        ms = sorted(t["backend_ms"] for t in agent.turns)
        if ms:
            log.info(
                "call turns=%d backend_p50_ms=%.0f max_ms=%.0f", len(ms), ms[len(ms) // 2], ms[-1]
            )

    ctx.add_shutdown_callback(summary)


if __name__ == "__main__":
    agents.cli.run_app(server)
