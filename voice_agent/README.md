# Allô Paris voice agent (D-029)

Speech in and out for the website's "Talk to Allô Paris" button. LiveKit Cloud runs this agent; it
listens (`deepgram/nova-3`), detects when you stop talking (LiveKit turn detector), sends the text to
the Allô Paris API (`/api/ask`), and reads the answer aloud (`gradium/default`). Every answer goes
through the same rules, AI agent and checks as the website.

## One-time setup (owner)
1. Create a free project at cloud.livekit.io (Build plan). Note the region you choose.
2. In the project settings, create an API key. Put these in the repo's `.env` and in the Render
   dashboard (never in git or in a chat): `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`.
3. Install the LiveKit CLI and sign in: `lk cloud auth`.

## Run locally
```powershell
cd voice_agent
uv run agent.py dev
```
`ALLO_API_URL` (default https://allo-paris.onrender.com) chooses which Allô Paris answers; set it to
`http://127.0.0.1:8000` to test against a local server started with `.\dev.ps1`.

The agent logs user and agent states, what it heard (text only) and session errors.
`ALLO_VOICE_DEBUG_MIC=true` also logs the caller's peak mic level once a second (0 to 32767, no
audio kept). First test calls (2026-12-20) peaked at about 400, near silence: the PC mic was not
picking up speech, so nothing was transcribed. Normal speech peaks in the thousands.

## Deploy to LiveKit Cloud
```powershell
cd voice_agent
lk agent create
```
Later changes: `lk agent deploy`. Logs: `lk agent logs`. The CLI writes a Dockerfile if none exists.
LiveKit provides `LIVEKIT_URL`, `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET` to the deployed agent itself.

## Switch it on
Set `ALLO_VOICE_LIVE=true` on Render only after a real test call works. Limits:
`ALLO_VOICE_DAILY_SESSIONS` (default 15 a day) and `ALLO_VOICE_MAX_SECONDS` (default 180).

## What is not measured yet
Human callers: accents, noise, interruptions and recognition of station names. Synthetic calls are in
[docs/voice-test-log.md](../docs/voice-test-log.md). The agent logs the time Allô Paris took
for each turn (`turn backend_ms=...`) and a per-call summary.
