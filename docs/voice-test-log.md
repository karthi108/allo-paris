# Web voice · test log (D-029)

Real results only. Times are local (Europe/Paris). Room and caller names are random per call.

## 2026-12-20 · first local calls

Setup: Allô Paris server on this PC (port 8010), voice agent `voice_agent/agent.py` (livekit-agents
1.8.13) on this PC, connected to LiveKit Cloud (region Germany 2). Browser: Chrome, English.

### What worked

| Step | Evidence from the agent log |
|---|---|
| Token endpoint → browser joins a LiveKit room | 4 calls: `received job request` for rooms `allo-aaa1d3f8b097`, `allo-d26de75d25a6`, `allo-f867d39d0711`, `allo-dbea5938563d` |
| Automatic agent dispatch | each room got a job request and an agent session (no agent name needed) |
| Agent session starts and reads the caller's mic | `start reading stream {"source": "SOURCE_MICROPHONE"}` |
| Greeting spoken (Gradium TTS, English voice) | `conversation_item_added {"role": "assistant", "lk.pii.text": "Hello, this is Allô Paris. Ask me about a metro, a route or a Vélib bike."}` |
| Clean hang-up | `closing agent session due to participant disconnect ... CLIENT_INITIATED`, then `session closed {"error": null}` |

Timings seen (one call each, not a benchmark):
- Job request → agent listening: 3.9 s (call 2, cold worker process: `no warmed process available`).
- Job request → greeting finished speaking: 9.5 s (call 2).

### What did not work yet

No question was transcribed in any call, so no answer from Allô Paris was spoken and turn latency
(`turn backend_ms`) is **not measured**.

Cause found with the mic level meter (`ALLO_VOICE_DEBUG_MIC=true`, peak per second, 0 to 32767):
peaks of 0 to about 400 while speaking (normal speech peaks in the thousands). The Windows input
test bar on this PC did not move either, so the PC microphone was not picking up sound. Not an
Allô Paris or LiveKit fault.

### Offline checks on the same code (2026-12-20)

`ruff format` and `ruff check` clean, `mypy app` clean, `pytest -q` 265 passed, rules eval
fully_correct 1.0 with 0 invented numbers. Commit 87abcb6b.

### Deployed to LiveKit Cloud (2026-12-20, untested by owner choice)

`lk agent create --region eu-central` registered agent `CA_DGupjCTgaTnS`; the first build failed
(generated Dockerfile expects `requirements.txt`), fixed by adding one pinned to
`livekit-agents==1.8.13`. `lk agent deploy` then built and rolled out version `EUPXrCU6YRQn`.
`lk agent status`: Running, eu-central. `lk agent logs`: `registered worker` with
`livekit-agents 1.8.13`. The deployed agent answers through https://allo-paris.onrender.com.
No call has been made to the deployed agent yet.

### Next

A call with a working mic (or from a phone), then record: transcripts, `turn backend_ms` per turn,
and whether each answer was right.
