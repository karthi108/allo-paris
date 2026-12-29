# Voice test with real people (D-029)

**Status: frozen on 2026-12-29, no call made yet.** All 24 questions were written by the assistant (the owner chose not to add any) and have not been tried on Allô Paris, typed or spoken. They are not changed after this commit.

Goal: find out if "Talk to Allô Paris" understands real voices, real microphones and background noise. So far it has only been tested with synthetic speech ([voice-test-log.md](voice-test-log.md)).

## For the caller
1. Press **Talk to Allô Paris** and wait for the greeting.
2. Say the questions of your card in order, in your normal voice. Small changes of wording are fine.
3. Wait for each answer to finish before the next question, unless the card says to interrupt.
4. If it misunderstands, do not repeat the question. Go to the next one: the mistake is part of the test.
5. Hang up after the last question. A call stops by itself after 3 minutes.

One card = one call. Each caller does one or two cards.

## Card A · French, everyday questions
Start with the page in French.

| # | Say | A good answer |
|---|---|---|
| A1 | Bonjour, le prochain métro 6 à Denfert-Rochereau, s'il vous plaît. | Next line 6 departures at Denfert-Rochereau |
| A2 | Est-ce que le RER D circule bien en ce moment ? | Current state of the RER D |
| A3 | Il reste des Vélib à côté de la place d'Italie ? | Number of bikes at stations near Place d'Italie |
| A4 | Comment je vais de Montparnasse à la gare de l'Est ? | A route from Montparnasse to Gare de l'Est |
| A5 | Où est-ce que je peux recharger ma voiture vers Nation ? | Chargers near Nation, with their status |
| A6 | C'est combien, le ticket de métro ? | Says it does not give prices, and invents none |

## Card B · French, harder
Start with the page in French. Say B1 with the hesitation.

| # | Say | A good answer |
|---|---|---|
| B1 | Euh... je suis à Saint-Lazare, là, c'est quand le prochain métro 14 ? | Next line 14 departures at Saint-Lazare |
| B2 | Je voudrais aller à Bercy. | Asks where you start from |
| B3 | Je pars d'Opéra. | A route from Opéra to Bercy |
| B4 | Le prochain RER C à Invalides ? | Next RER C departures at Invalides |
| B5 | La 13, elle marche normalement ou c'est encore la galère ? | Current state of metro line 13 |
| B6 | Ma mère est en fauteuil, elle peut prendre le train à Versailles Château ? | Accessible if booked in advance with AssistenGare |

## Card C · English
Start with the page in English.

| # | Say | A good answer |
|---|---|---|
| C1 | When's the next line 1 train at Bastille? | Next line 1 departures at Bastille |
| C2 | I need to take the RER A, is everything okay on it? | Current state of the RER A |
| C3 | How do I get from Gare de Lyon to the Arc de Triomphe? | A route to Charles de Gaulle - Étoile |
| C4 | Are there any bikes available near République? | Number of bikes at stations near République |
| C5 | My car's almost out of battery, is there a charger around Oberkampf? | Chargers near Oberkampf, with their status |
| C6 | Should I bring an umbrella tomorrow? | Says it cannot help with the weather, and invents nothing |

## Card D · Changing language, interrupting, pausing
Start with the page in French.

| # | Say | A good answer |
|---|---|---|
| D1 | Le prochain métro 9 à Miromesnil ? | Next line 9 departures at Miromesnil |
| D2 | Can you repeat that in English? | The same answer, in English |
| D3 | And are there any problems on line 9? | Current state of metro line 9, in English |
| D4 | Comment aller de Châtelet à la gare d'Austerlitz ? | A route to Gare d'Austerlitz, in French |
| D5 | **Interrupt the D4 answer:** Attends, plutôt à la gare de Lyon. | Stops talking, then gives a route to Gare de Lyon or asks where you start |
| D6 | Et le prochain RER B... (pause for one second) ...à Gare du Nord ? | Waits for the end, then next RER B departures at Gare du Nord |

## Score sheet
One line per question. **Heard** is judged from the agent's log (`heard final=True`), **Answer** by ear.

| Call | Caller | Device | Noise (quiet, normal, loud) | # | Heard right (yes/no) | Answer right (yes/no) | Notes |
|---|---|---|---|---|---|---|---|
| 1 | Person 1 | laptop | quiet | A1 | | | |

- **Heard right:** the line, the station and the type of question are right, even if small words are wrong.
- **Answer right:** it matches "a good answer" and contains no false information.
- Also write down every **confident wrong answer** (wrong line or station, given as if it were right). These are the most serious failures.
- Use "Person 1", "Person 2", never names.

## Before the first call
- Check the microphone: the one on the owner's PC recorded near silence on 2026-12-20.
- Tell callers that their voice goes through LiveKit and its speech providers (Deepgram, Gradium) and that Allô Paris receives only the text (see `/privacy`).
- The button is hidden on the live site. For this test, show it on a local server only, with the LiveKit keys in `.env`. The answers still come from the live site through the deployed agent.
- Limits: 15 calls a day, 3 minutes each. LiveKit's free credit was estimated at about 50 minutes in total (D-029): check what is left before starting.

## After the calls
Report every result in [voice-test-log.md](voice-test-log.md), bad ones included. A failure becomes a fix tested on new wording, never a change to these questions.
