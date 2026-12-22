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

## 2026-12-22 · first calls that work end to end (synthetic caller)

Setup: the live site and the deployed cloud agent. The caller is a script that joins like the web
page does and plays clean synthetic speech (Gradium voices) as the microphone. No human voice, no
background noise, 2 calls of 3 questions: this shows the chain works, it is not a benchmark.

| Said | Call 1 (agent `6gypLS8KedEP`) | Call 2 (agent `8J7ZET4ZYsd8`) |
|---|---|---|
| Prochain RER A à Châtelet ? | heard "réhéra": asked which line (wrong) | right line and station, real-time answer |
| Sorry, can you say that in English? | same answer repeated in English | same answer repeated in English |
| Find me an EV charger near Bastille | heard correctly, reply spoken | heard correctly, reply spoken |

End of the caller's sentence → first sound of the reply: 2.0, 2.3, 3.1 s (call 1), 1.1, 3.3 s
(call 2). The sixth turn is not counted: the caller spoke over the previous answer.

Speech-to-text modes on the same 9 synthetic sentences (`deepgram/nova-3`):
- French only: "RER A" heard as "reera"; a full English sentence comes out half translated.
- Multilingual: both languages understood, but "RER A" → "réheura", "Un Vélib" → "Invélible".
- Multilingual with keyterms (used now): "RER A" right on the clip but "réhéra" in call 1, so the
  agent also rewrites that word to "RER A"; "Un Vélib" → "Invélib", understood by the parser.
- "Gare du Nord" inside an English sentence is still misheard ("Gerdu Nord").

### Next

Calls by real people with real microphones and noise, from a script frozen before the first one.
