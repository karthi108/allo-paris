# Decisions Log

Format: one entry per decision. Status: `proposed` · `accepted` · `superseded`.
Never delete an entry; mark it superseded and link the replacement.

---

## D-001 · LLM extracts intent only; answers are rendered deterministically
- **Status:** accepted
- **Date:** 2026-11-03
- **Context:** The core risk of an AI transport line is a confident wrong time.
- **Decision:** The LLM returns a Pydantic-validated intent + slots object. Tools fetch data. Templates render the answer. Optional LLM rephrasing must pass a validator: every digit, time and line name in the output must exist in the tool payload, otherwise the template is used.
- **Consequences:** Invented data is prevented by construction, not by prompting. Answers are less "chatty". Evals focus on parsing accuracy.

## D-002 · Caller identity stored as HMAC-SHA256, not plain hash
- **Status:** accepted
- **Date:** 2026-11-03
- **Context:** French phone numbers form a small space; a plain SHA-256 can be reversed by brute force.
- **Decision:** `HMAC-SHA256(secret_key, E.164 number)`. Key in secret manager, never in repo. Key rotation invalidates rate-limit history, which is acceptable.
- **Consequences:** Data is pseudonymised (still personal data under GDPR), stated as such on the privacy page.

## D-003 · Risk spike before the data layer
- **Status:** accepted
- **Date:** 2026-11-03
- **Context:** Phone latency and French stop-name STT accuracy are the two most likely project killers.
- **Decision:** Phase 0 includes a throwaway end-to-end call with one hardcoded lookup.
- **Consequences:** Spike code is not merged to main.

## D-004 · MVP intents limited to 3
- **Status:** accepted
- **Date:** 2026-11-03
- **Decision:** Next departure, line status/disruptions, Vélib near a place. A→B routing deferred (long spoken itineraries are hard to follow; would duplicate a journey planner).

## D-005 · Hosting region
- **Status:** proposed
- **Decision:** Always-on instance near Paris (Fly.io Paris region preferred). No sleeping free tier (breaks first-call WebSocket latency).
- **To verify:** pricing, WebSocket support, health checks.

## D-006 · Telephony provider
- **Status:** proposed
- **Options:** Twilio, Telnyx.
- **Criteria:** French number requirements and lead time, bidirectional media stream support, price per inbound minute, ability to disable recording and outbound.
- **Result:** _fill after Phase 0_

## D-007 · FR/EN language handling
- **Status:** proposed
- **Options:** (a) STT auto-detect / multilingual stream if supported, (b) bilingual greeting with "say English to switch".
- **Result:** _fill after Phase 0 spike_

## D-008 · TTS provider
- **Status:** proposed
- **Criteria:** time to first audio byte, French naturalness, stop-name pronunciation, 8 kHz output, cost, data retention.
- **Result:** _fill after Phase 0 spike_

## D-009 · v1 ships without an LLM, Speechmatics or media streams
- **Status:** accepted
- **Date:** 2026-11-05
- **Context:** Goal is a working phone line in 1 day.
- **Decision:** Twilio `<Gather input="speech">` for speech-to-text, `<Say>` for voice, deterministic parser (regex for lines + fuzzy stop matching) instead of an LLM. SQLite instead of Postgres. Dataclasses instead of Pydantic.
- **Consequences:** ~2-3 s latency, no barge-in, rigid phrasing. Zero LLM cost and zero hallucination surface. v2 replaces STT/TTS with streaming and adds an LLM only for questions the parser can't handle.

## D-010 · Query PRIM by stop area, filter by line
- **Status:** accepted
- **Date:** 2026-11-05
- **Context:** arrets-lignes gives metro stops as quays (IDFM:<arrid>) and RER stops as stop areas (IDFM:monomodalStopPlace:<zdaid>).
- **Decision:** Map quays to their zdaid via the `arrets` dataset, query `STIF:StopArea:SP:<zdaid>:`, filter results on LineRef (PRIM doc: multi-line stops must be filtered on LineRef). Group answers by destination so direction never needs a clarifying question.

## D-011 · Traffic messages via SIRI general-message
- **Status:** replaced on 2026-12-23
- **Update 2026-12-23:** `general-message` returned 404 for every line on 2026-12-22 and 2026-12-23 (reason and start date not verified; no notice found). Now `marketplace/disruptions_bulk/disruptions/v2`, same key: one request for the whole network, cached 5 min (1,000 requests a day allowed, from the response headers). Only messages active at that moment are kept, severity INFORMATION and lifts are left out, and a feed older than 60 min counts as down. The line_reports API named below also works but mixes lift outages with traffic (277 of the 279 messages on RER A), so it was not used.
- **Decision:** `marketplace/general-message?LineRef=STIF:Line::<id>:`. If it fails live, switch to the PRIM "Traffic Info Messages" (line_reports) API.

## D-012 · Web companion on the same backend
- **Status:** accepted
- **Date:** 2026-11-05
- **Decision:** One FastAPI app serves the phone webhooks and a web page (Leaflet + OSM map, ask box, live boards). The web API reuses the dialog and templates, so the no-invented-data guarantee holds on both channels.
- **Controls:** shared PRIM daily budget (quota protection), per-IP rate limit, CSP header, no HTML built from data (textContent only), per-session clarification state capped at 1000.
- **Why:** recruiters can try it from a link; the phone line stays the differentiator.

## D-013 · Web redesign: own identity, transit-app patterns
- **Status:** accepted
- **Date:** 2026-11-05
- **Decision:** Full-screen map with greyscale base tiles (CSS filter on OSM, no extra provider), floating card on desktop / bottom sheet on mobile, station autocomplete (client-side over 1039 stop areas), board grouped by direction, disruption banner, Near me (browser geolocation, nothing sent to server), favourites in localStorage.
- **Not copied:** no Navigo / IDFM / RATP logos, fonts or pictograms. Line badges use own shapes per mode with colours from IDFM open data.
- **Quota:** disruption messages cached 5 min server-side (they change slowly).

## D-014 · Vélib' from Paris open data, not the operator's GBFS
- **Status:** accepted
- **Date:** 2026-11-07
- **Context:** The operator GBFS URL returned a Cloudflare bot check (HTTP 403) when tested.
- **Decision:** Use the City of Paris Opendatasoft dataset `velib-disponibilite-en-temps-reel` with a server-side distance query (500 m, 3 nearest). No key, cache 60 s, daily budget 2000.
- **Consequences:** Station reports can be old; answers flag stations not updated for more than 30 minutes.

## D-015 · Name what v1 cannot do
- **Status:** accepted
- **Date:** 2026-11-07
- **Context:** A phrase test showed journeys ("comment aller de A à B"), future times and buses were silently answered as a next-departure question for the first station heard.
- **Decision:** Detect them and reply with a fixed "not supported yet" message. Airports without a name get a clarifying question.

## D-016 · Offline eval on the full station list
- **Status:** accepted
- **Date:** 2026-11-07
- **Decision:** `eval/questions.jsonl` (FR/EN, labelled synthetic) run against a snapshot of the real IDFM station list with a fixed fake data source. Metrics: intent, line and station accuracy, invented numbers. Runs in CI with thresholds (95% accuracy, 0 invented numbers).
- **Found by the eval:** equal-score ties picked the shortest name ("Palaiseau" for "Massy Palaiseau"); fixed by preferring the name covering more words.

## D-017 · Free hosting on Render
- **Status:** deployed 2026-11-23 at https://allo-paris.onrender.com (Blueprint from `render.yaml`, commit 266ef19, build 51.6 s). Checked live the same day: `/healthz` alive, `/api/status` shows PRIM configured, AI on (gpt-4.1-mini, $1/day cap), question logging on, 1,039 stops; the prototype label, the logging notice and the updated /privacy are served; a live departures question (rules, 408 ms), an English mediator question (AI with RAG v2, cited, 6.6 s on a cold instance) and a dog question ("no document") answered as expected. Shares the free plan's 750 hours with another project (77 h used on 2026-11-23).
- **Decision:** Free web service, Frankfurt. Liveness `/healthz` for the host; `/health` returns 503 when the PRIM feed fails, for an external uptime monitor.
- **Trade-off:** free instances sleep; acceptable for a portfolio demo, stated in the README.

## D-018 · Hybrid: rules first, LLM agent with tools, grounding guard
- **Status:** accepted
- **Date:** 2026-11-07
- **Context:** A rules-only eval scored 3/22 on route, messy and adversarial questions. Routes and free phrasing need language understanding; times must stay trustworthy.
- **Decision:** Rules answer when confident. Otherwise an LLM agent (OpenAI or Anthropic, plain HTTP, tool calling) uses five tools over the existing data layer. A grounding guard checks every number and line in the draft against tool outputs: one corrective retry, then a deterministic template.
- **Why not LLM-only:** cost and latency on the common questions, and determinism where it matters.
- **Controls:** daily USD cap, max 5 tool rounds, no free-text tool, provider errors fall back to rules.

## D-019 · Routes from IDFM's official planner, disruption-aware
- **Status:** accepted (endpoint to confirm with `scripts/check_routes.py`)
- **Date:** 2026-11-07
- **Decision:** `plan_route` calls PRIM Navitia journeys (data_freshness=realtime) and attaches current traffic messages for every line used. The agent is instructed to prefer a journey that avoids a disrupted line, and the agent eval checks it does.
- **Quota:** 1,000/day for new PRIM accounts (PRIM page); our cap 300/day.

## D-020 · Deterministic refusals before the AI
- **Status:** accepted
- **Date:** 2026-11-07
- **Decision:** Prompt-injection phrasing, fares and buses are answered by fixed templates and never reach the LLM or data APIs. Found by the agent eval baseline (fares were answered with a list of lines).

---

## Data source verification (fill in Phase 0)

| Source | Access | Licence / attribution | Quota | Real-time coverage | Verified on |
|---|---|---|---|---|---|
| PRIM next departures | apikey header (community code; confirm) | | 1000/day for new accounts (third-party claim; confirm) | partial | |
| IDFM arrets-lignes / arrets / zones-d-arrets | open, Opendatasoft API | | | n/a | 2026-11-05 (fields verified) |
| IDFM traffic messages (disruptions_bulk v2) | PRIM key | IDFM PRIM | 1,000/day; shared 900/day budget (ours) | live | 2026-12-23 (live answers) |
| Vélib (Paris open data) | open, no key | Ville de Paris open data | daily budget 2000 (ours) | live station reports | 2026-11-07 (fields verified) |

## Processor data handling (fill in Phase 0)

| Processor | Audio/text retained? | Used for training? | Setting changed | Verified on |
|---|---|---|---|---|
| Telephony | | | Recording OFF | |
| Speechmatics | | | | |
| TTS | | | | |
| LLM | | | | |

## Spike results (fill in Phase 0)

| Step | p50 ms | p95 ms | Notes |
|---|---|---|---|
| STT final | | | |
| Intent | | | |
| Data fetch | | | |
| TTS first byte | | | |
| End to end | | | |

| Spoken stop name | STT output | Correct? |
|---|---|---|
| Château d'Eau | | |
| Château Rouge | | |
| Saint-Michel Notre-Dame | | |
| Châtelet-Les Halles | | |
| Saint-Lazare | | |
| La Défense | | |
| Porte de Clignancourt | | |
| Bibliothèque François Mitterrand | | |
| Charles de Gaulle - Étoile | | |
| Gare du Nord | | |

## D-021 · EV charger layer: Belib' first, public data only (2026-11-08)
- Public open data only: no private, employer or internal data, rules or knowledge. Operators are anonymised in any ranking.
- First source: Belib' real-time status (City of Paris open data). Verified 2026-11-08: one export call returns all 2,036 charge points at 398 addresses, five status values, no API key.
- The meaning of last_updated is not assumed: every snapshot measures it. Result on 2026-11-08 (two snapshots 3 min apart, 34 changes): 3 points had a new last_updated with the same status, 2 changed status with the same last_updated. So last_updated is not a reliable change time; durations come from the collector's own observed history.
- The plain export URL returned copies up to 22 minutes old to the collector. Fixed with a unique URL per request; snapshots whose newest last_updated does not move for 5 minutes are marked stale and ignored by detection.
- IRVE dynamique (national, per operator) comes after Belib', once coverage in Paris is checked.
- No ML, no LLM in detection: fixed rules over the status history; the LLM only answers questions through tools.

## D-022 · Collector runs on GitHub Actions, data in an ev-data branch as CSV (2026-11-08)
- Free and 24/7: the repo is public, so scheduled Actions cost nothing. A home PC would leave gaps at night.
- Every 10 minutes (cron */10). GitHub may delay or skip scheduled runs; snapshots.csv records real coverage, so reports show measured uptime, not assumed uptime.
- CSV, not SQLite, in git: text diffs stay small; committing a binary database 144 times a day would bloat the repo.
- The ev-data branch holds data only. CI runs on main and pull requests only.
- A failed fetch or a stale feed fails the run (visible in Actions); a stale snapshot is still written so the gap is on record.

## D-023 · Reliability rules R1-R4, thresholds set from data (2026-11-08)
- R1 stuck out of service, R2 ghost available (only when another point at the same address was used), R3 flapping (normal charging sessions ignored), R4 silent operator data. Defined in app/ev/rules.py.
- Durations count only time the collector observed; gaps and stale snapshots are excluded, never read as "stuck" or "fine".
- Starting thresholds (24 h, 72 h, 6 changes/h, 7 days) are provisional. After 7 days of collection they are set from the observed distributions and the reasoning is recorded here.
- Fixed rules, not ML or an LLM: testable, explainable, free per check.
- 2026-11-08: the "*/10" schedule produced no scheduled run in 1 h 40 min after the push (manual runs worked). Changed to "3-59/10" (off the busy start of the hour) and re-pushed, which also re-registers the schedule. If runs still do not appear, an external trigger is the fallback.

## D-024 · AI eval in CI: nightly and manual, hard cost cap (2026-11-23)
- New workflow .github/workflows/ai-eval.yml. Nightly (03:17 UTC) on the dev set; manual (workflow_dispatch) on any set with a chosen cap. The rules eval stays in ci.yml on every push and pull request.
- Real LLM (openai / gpt-4.1-mini, as in every recorded run) on the fixed fake transport data, so no PRIM quota is used. Key: the OPENAI_API_KEY repository secret, added by the owner; without it the job stops before any call.
- Cost cap per run: --max-usd (default $0.20 in CI). The cap is estimated from token usage and the configured prices (0.4 / 1.6 USD per million tokens for OpenAI, "rough" in app/agent/llm.py, not checked against OpenAI's current price page). It is checked before each model call, so a run can pass it by up to one question's calls. Measured 2026-11-23: cap $0.0005 → spent $0.001, then stopped. A dev run costs about $0.035, so nightly is about $1 a month. A spending limit on the OpenAI account side is the real backstop (not verified which limits the owner's account offers).
- A run where the AI was skipped (cap reached, provider error) fails and saves nothing: it would otherwise look like a bad score.
- No score threshold fails the job: single runs vary (71/72 over 3 identical runs). The job summary lists every hybrid failure to read; results are kept as a 30-day artifact and not committed.
- GitHub may delay or skip scheduled runs (seen for the EV collector, D-023); a missed night is acceptable here.

## D-025 · RAG v1: BM25 over two licensed sources, every answer cited (2026-11-23)
- Scope chosen by the owner: station accessibility and three Service Public fiches. Corpus in data/docs.json (committed snapshot, ~340 KB), built by scripts/build_docs.py. Keyword search (BM25, plain Python, in memory). No vector database, no new dependency.
- Licences, each read on 2026-11-23 from the source's own pages or catalogue API:

| Source | Licence (where stated) | Attribution used | In corpus |
|---|---|---|---|
| Île-de-France Mobilités, dataset "accessibilite-en-gare" (updated 2026-07-06, 459 records, train and RER stations only) | Licence Ouverte v2.0 (Etalab): catalogue API field metas.default.license | "Source : Île-de-France Mobilités, Accessibilité en gare, mise à jour le JJ/MM/AAAA" | yes, 1 passage per station |
| Service Public / DILA fiches F31852 (contest a transport fine), F12151 (SNCF Voyageurs mediator), F34049 (disability card CMI), from the data.gouv.fr dataset "Fiches pratiques et ressources de Service-Public.gouv.fr Particuliers" | Licence Ouverte 2.0: site footer and dataset page ("sous réserve de mentionner la source et la date de mise à jour") | "Source : Service Public / DILA, mise à jour le JJ/MM/AAAA" (date of each fiche) | yes, split by chapter, max 1,200 characters |
| Légifrance | etalab-2.0, site footer ("sauf mention contraire") | n/a | no: the relevant transport texts were not located yet |
| paris.fr editorial pages (Vélib', Belib' help) | none: reproduction needs the City of Paris's agreement (mentions légales) | n/a | no, not usable |
| ratp.fr | not readable (HTTP 403 to automated access) | n/a | no, treated as not usable |
| data.ratp.fr | its terms page says terms are "not yet defined" | n/a | no |

- Also confirmed from the Paris portal's catalogue API: the live Vélib' and Belib' datasets used by the app are under ODbL (share-alike: a published derived database must be offered under ODbL with attribution; see the ev-data note below).
- Fare fiches (e.g. F34964, reductions for young people) are left out on purpose: the assistant refuses prices, and "how much is the fine" stays a price refusal.
- Answers: a clearly named station's accessibility is answered by the rules, verbatim from the record, cited. A station with no record (any metro station) gets "not covered, the data covers train and RER stations", never a guess. Fine, mediator and CMI questions go to the AI with a search_docs tool; without AI, the rules give the two best-matching sentences verbatim, cited. The citation (source and date) is appended by code after the guard, so every document answer carries it whatever the model writes.
- Guard: unchanged rules now apply to passages too (numbers and lines must appear in what search_docs returned; the station's lines are returned as structured data). Known limit: it does not check reworded claims without numbers or lines.
- Done 2026-11-23 (owner approved): the ev-data branch now has a README with the source credit (Ville de Paris, Belib' dataset) and offers the derived database under ODbL 1.0 (commit 263bd44 on ev-data).

## D-026 · ML models allowed for RAG v2 and an intent classifier (2026-11-23)
- Owner decision, 2026-11-23: the earlier rule "no ML models" is lifted for two uses only: (1) RAG v2 retrieval (embeddings and a reranker on top of BM25) and (2) a lightweight intent classifier between the rules and the LLM.
- Unchanged: no vector database (the corpus is small enough to search in memory), no multi-agent setup, no fine-tuning (still parked), no user accounts.
- Conditions: each model is measured against the current baseline on the same sets (BM25 v1 for retrieval, rules and LLM for intent), with accuracy, cost and latency reported, bad numbers included. It must fit the Render free plan or be computed at build time. Held-out sets stay frozen in git before their first run.
- Why: the owner wants the project to show retrieval and classification work measured end to end, not only rules and prompting.

## D-027 · RAG v2: OpenAI embeddings, hybrid search, LLM reranker (2026-11-23)
- Embeddings: text-embedding-3-small, 512 dimensions, passage vectors built once (scripts/build_vectors.py, 25,770 tokens) and committed as data/doc_vectors.json (1.4 MB) with a corpus fingerprint; stale vectors are refused. One embedding call per document question ($0.02 per million tokens, OpenAI pricing page read 2026-11-23). In memory, pure Python, no vector database, no new dependency.
- Hybrid: BM25 and dense lists fused by reciprocal rank fusion, dense weighted 3:1 (chosen on the dev retrieval set).
- Reranker: the chat model (gpt-4.1-mini) picks the passages that answer the question among the top 10, or none. A local cross-encoder was not used: the Render free plan has 512 MB RAM and 0.1 CPU (Render compute-plans page, read 2026-11-23).
- Fallbacks: no OpenAI key or budget reached → BM25 (RAG v1); reranker error → hybrid order. The rules path stays BM25 (free, no API call).
- Measured: retrieval test set recall@1 0.515 (BM25) → 0.970 (hybrid + reranker), uncovered queries declined 5/8 → 8/8; held-out set 5 answers 30/38 (RAG v1) → 34/38 judge, 35/38 read (RAG v2); cost per question $0.00091 → $0.00122, p50 1.9 s → 3.0 s.
- Known limit: the citation is appended when any passage was retrieved, so an answer from general knowledge can carry a citation (held-out set 5). Not fixed yet.

## D-028 · ML intent classifier: measured against rules and LLM, narrow role in the app (2026-11-23)
- Model: multinomial logistic regression on word unigrams and bigrams plus character 3- to 5-grams, trained offline in pure Python (scripts/train_intent.py, no dependency), saved as data/intent_model.json. Training data: 557 synthetic rows (earlier eval sets, no longer blind, plus templates), all written by the assistant. 8 labels.
- Measured on a frozen 120-question set (eval/intents_test.jsonl): rules 81.7%, ML 89.2%, LLM zero-shot 98.3% (≈ $0.00007 and 646 ms per question), and the hybrid declared before the run (rules → ML → LLM) 85.8%. The hybrid lost because the rules default to "next departure" instead of abstaining.
- Role in the app: only when the rules return "unknown", an out_of_scope prediction with p >= 0.9 answers with a scope message without an LLM call. Threshold chosen from training-data cross-validation (63/64 right), not from the test set. It fired on 0 of 56 dev questions: no measurable saving yet.
- Not done: a revised hybrid (ML first, LLM when unsure) or making the rules abstain; either needs a new frozen set to measure.

## D-029 · Web voice: LiveKit Cloud room, Allô Paris answers (2026-12-20)
- Owner decision, 2026-12-20: add a "Talk to Allô Paris" voice call on the website with LiveKit, rebuilt from LiveKit's public docs. Nothing comes from the owner's employer project (different code, data and keys).
- Flow: the page asks `/api/voice/token` for a 10-minute join token (HS256 JWT, as LiveKit's own Python SDK signs it; random room and identity, the language as a participant attribute) → the browser joins the room with `livekit-client` 2.26.2 (cdnjs, integrity-checked, loaded only on click) → the voice agent (`voice_agent/`, LiveKit Agents 1.8.13, automatic dispatch) listens with `deepgram/nova-3`, detects the end of the turn with LiveKit's turn detector, sends the text to `/api/ask` and speaks the answer with `gradium/default` (Lilou in French, Nora in English), then raises `StopResponse` so LiveKit's own LLM never answers. Rules, AI agent, grounding guard and support check apply unchanged; citations are dropped from speech only.
- Free plan (LiveKit "Build", pricing page read 2026-12-20): 1,000 agent minutes, 5,000 WebRTC minutes, 1 agent deployment, $2.50 inference credit (≈ 50 minutes). Protection: Talk hidden unless `ALLO_VOICE_LIVE=true`; 15 sessions a day (`ALLO_VOICE_DAILY_SESSIONS`); 180 s per call, enforced by the agent and the page; the token endpoint uses the same per-IP limit as questions.
- Privacy: /privacy updated before enabling (audio through LiveKit and its speech providers Deepgram and Gradium; Allô Paris receives only the text). The LiveKit region is chosen when the project is created: not verified yet.
- Not measured yet: end-to-end turn latency, interruptions, French recognition of station names. The agent logs the Allô Paris answer time per turn and a per-call summary; a scripted voice test set will be frozen before the first measured call.
- Update 2026-12-22: speech-to-text now runs in multilingual mode with keyterms, and the voice follows the language of the answer, so a caller can change language during a call. First end-to-end calls made with synthetic speech ([voice-test-log.md](voice-test-log.md)); no human caller yet.
- Found while building: `.call { display: inline-flex }` overrode the `hidden` attribute, so the phone Call button was always visible (live site included) although the phone line is off. Fixed with `.call[hidden] { display: none; }`.
