# VibeFinder 2.0: A Grounded Music Assistant (RAG + Guardrails)

Describe a vibe in plain English ("chill music to study for my exams", "something upbeat for the gym") and VibeFinder 2.0 retrieves what that situation usually calls for, turns it into a taste profile, ranks songs from a catalog and explains every pick, with a confidence score, warnings and a refusal when it cannot help. An optional Gemini mode writes a friendlier explanation, but only from the retrieved notes and the chosen songs, and an output guardrail rejects any answer that mentions songs the system did not recommend.

**Why it matters:** recommenders and chatbots often sound confident while hiding why they chose something. This project shows how to make a small AI system that is *grounded* (it can only use data it retrieved), *transparent* (every decision is logged and explained) and *honest* (it warns or refuses instead of guessing).

## Base Project

This project extends my **Module 3 project, "Music Recommender Simulation" (VibeFinder 1.0)**. VibeFinder 1.0 was a content-based recommender: it loaded an 18-song CSV catalog, scored each song against a hand-written taste profile (`genre`, `mood`, `target_energy`, `likes_acoustic`) with a weighted rule (+2 genre, +1 mood, up to +1.5 for energy closeness, +0.5 acoustic) and printed the top 5 with reasons. It required users to type a Python dictionary and had no way to understand a real request, explain context, or refuse. Its original model card is kept in `docs/project3_model_card.md`.

## What's New in 2.0

| Feature | Where |
|---------|-------|
| **RAG:** retrieves knowledge notes about listening situations (study, workout, sleep, party, sad/rainy, road trip, date night, anger) and uses them to build the taste profile and the explanation | `src/knowledge.py`, `data/knowledge/*.md`, `VibeFinderAssistant.build_profile` |
| Natural-language input: explicit genres, synonyms (`hip-hop`, `lo-fi`, `rnb`), moods and energy words | `src/assistant.py` |
| **Confidence score** (0-1, high/medium/low) | `VibeFinderAssistant.confidence` |
| **Guardrails:** input checks, "no music signal" refusal, missing-genre warning, LLM output validation with template fallback | `src/assistant.py` |
| **Logging** of every step | `logs/vibefinder.log` |
| Optional **Gemini** explanation grounded in retrieved data | `src/llm.py`, `--llm` flag |
| **Evaluation harness** with a RAG vs no-RAG baseline, plus 17 pytest tests | `src/evaluate.py`, `tests/` |

## Architecture Overview

![Architecture](assets/architecture.png)

Source: [`diagrams/architecture.mmd`](diagrams/architecture.mmd)

1. **Input guardrail** rejects empty requests and requests over 300 characters.
2. **Retriever (RAG)** looks the request's words up in a keyword index built from `data/knowledge/*.md` and returns the best matching notes (for example "Studying and focus").
3. **Profile builder** reads explicit words first (a genre, a mood, "upbeat", "acoustic"), then fills every missing field from the top note's `suggests:` line. Each field records its source, so the output can say *why* it chose lofi.
4. If nothing musical was found, the system **refuses** and asks the user to rephrase.
5. **Recommender** reuses the Project 3 `score_song` and ranking rule on the catalog.
6. **Confidence scorer** combines how complete the profile is with how close the top song is to a perfect score.
7. **Explainer:** by default a deterministic template (songs, scoring reasons and the retrieved note's text). With `--llm`, Gemini writes the explanation from the same data only, and an **output guardrail** rejects answers that name songs that were not recommended, skip the top pick, or are empty or too long. If the answer is rejected or the API fails, the template is shown.
8. **Quality checks:** `pytest` checks retrieval, the profile, guardrails and LLM validation with a fake LLM; `src/evaluate.py` runs 13 fixed requests with and without retrieval. The CLI shows reasons, warnings and confidence for every answer.

## Setup

Requires Python 3.9+.

```bash
git clone https://github.com/DanielSureda/applied-ai-system-project.git
cd applied-ai-system-project
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Run it (offline mode, no API key needed):

```bash
python -m src.main "chill music to study for my exams"
python -m src.main                     # interactive mode, empty line to quit
python -m src.evaluate                 # evaluation harness
python -m pytest                       # tests
python -m src.simulation               # original Project 3 profiles
```

Optional Gemini mode: copy `.env.example` to `.env`, add `GEMINI_API_KEY=...` (from https://aistudio.google.com/app/api-keys), then:

```bash
python -m src.main --llm "something upbeat for the gym"
```

Without a key, `--llm` prints a warning and continues offline.

## Sample Interactions

Full output: [`assets/sample_runs.txt`](assets/sample_runs.txt)

```
$ python -m src.main "chill music to study for my exams"
========================================================================
Recommendations for: "chill music to study for my exams"
Interpreted as: mood=chill, genre=lofi, energy=0.38, likes_acoustic=True
  - mood from request
  - genre from knowledge note: Studying and focus
  - energy from knowledge note: Studying and focus
  - likes_acoustic from knowledge note: Studying and focus

1. Library Rain by Paper Lanterns [lofi, chill] score 4.88
   Because: genre match: lofi (+2.00); mood match: chill (+1.00); energy 0.35 vs target 0.38 (+1.46); acoustic preference (+0.43)
2. Midnight Coding by LoRoom [lofi, chill] score 4.79
   Because: genre match: lofi (+2.00); mood match: chill (+1.00); energy 0.42 vs target 0.38 (+1.44); acoustic preference (+0.35)
3. Focus Flow by LoRoom [lofi, focused] score 3.86
   Because: genre match: lofi (+2.00); energy 0.40 vs target 0.38 (+1.47); acoustic preference (+0.39)

Context (Studying and focus): Steady, low-energy instrumental music with few lyrics helps people stay focused. Lofi and ambient tracks around 70-90 BPM are common study choices because they are predictable and do not pull attention away from the task.

Confidence: 0.99 (high)

$ python -m src.main "something upbeat for the gym"
========================================================================
Recommendations for: "something upbeat for the gym"
Interpreted as: energy=0.85, genre=pop, mood=intense, likes_acoustic=False
  - energy from request (high-energy words)
  - genre from knowledge note: Workout and running
  - mood from knowledge note: Workout and running
  - likes_acoustic from knowledge note: Workout and running

1. Gym Hero by Max Pulse [pop, intense] score 4.85
   Because: genre match: pop (+2.00); mood match: intense (+1.00); energy 0.93 vs target 0.85 (+1.38); non-acoustic preference (+0.47)
2. Sunrise City by Neon Echo [pop, happy] score 3.87
   Because: genre match: pop (+2.00); energy 0.82 vs target 0.85 (+1.46); non-acoustic preference (+0.41)
3. Storm Runner by Voltline [rock, intense] score 2.86
   Because: mood match: intense (+1.00); energy 0.91 vs target 0.85 (+1.41); non-acoustic preference (+0.45)

Context (Workout and running): Workouts usually call for high-energy, fast tracks (120+ BPM) with strong beats. Intense pop, EDM, hip hop and metal are popular because the tempo helps keep a rhythm during cardio or lifting.

Confidence: 0.98 (high)

$ python -m src.main "k-pop for a party with friends"
========================================================================
Recommendations for: "k-pop for a party with friends"
Interpreted as: genre=k-pop, mood=euphoric, energy=0.9, likes_acoustic=False
  - genre from request (not in catalog)
  - mood from knowledge note: Party and dancing
  - energy from knowledge note: Party and dancing
  - likes_acoustic from knowledge note: Party and dancing

1. Neon Euphoria by Pulse District [edm, euphoric] score 2.90
   Because: mood match: euphoric (+1.00); energy 0.95 vs target 0.90 (+1.43); non-acoustic preference (+0.48)
2. Storm Runner by Voltline [rock, intense] score 1.93
   Because: energy 0.91 vs target 0.90 (+1.48); non-acoustic preference (+0.45)
3. Gym Hero by Max Pulse [pop, intense] score 1.93
   Because: energy 0.93 vs target 0.90 (+1.46); non-acoustic preference (+0.47)

Context (Party and dancing): Party music is danceable and upbeat. EDM, hip hop and pop with high danceability and energy keep a group moving; euphoric and energetic moods work better than intense or aggressive ones.

Confidence: 0.61 (medium)
[WARNING] The catalog has no "k-pop" songs, so results rely on mood and energy only.

$ python -m src.main "what's the weather tomorrow?"
========================================================================
Request: "what's the weather tomorrow?"
[GUARDRAIL] I could not find a genre, mood, energy level or activity in your request. Try something like 'chill music to study' or 'upbeat pop for the gym'.
```

What these show:
- **RAG changes the result:** "study" retrieves the *Studying and focus* note, which supplies `genre=lofi`, `energy=0.38` and the acoustic preference; only "chill" came from the request itself.
- **Explicit words beat retrieved hints:** "upbeat" sets the energy from the request, and the note fills in the rest.
- **Honest warning:** the catalog has no k-pop, so the system says so and ranks by mood and energy. Confidence drops to *medium*.
- **Refusal:** a non-music question gets no fake playlist.

Log excerpt ([`assets/sample_log.txt`](assets/sample_log.txt)):

```
2026-11-23 20:33:39,302 INFO CONFIDENCE 0.98 (high)
2026-11-23 20:33:39,354 INFO Loaded 18 songs and 8 knowledge notes
2026-11-23 20:33:39,354 INFO REQUEST 'k-pop for a party with friends'
2026-11-23 20:33:39,354 INFO RETRIEVED notes: [('party.md', 2)]
2026-11-23 20:33:39,357 INFO PROFILE {'genre': 'k-pop', 'mood': 'euphoric', 'energy': 0.9, 'likes_acoustic': False} (sources: {'genre': 'request (not in catalog)', 'mood': 'knowledge note: Party and dancing', 'energy': 'knowledge note: Party and dancing', 'likes_acoustic': 'knowledge note: Party and dancing'})
2026-11-23 20:33:39,357 INFO RECOMMENDED [('Neon Euphoria', 2.9), ('Storm Runner', 1.93), ('Gym Hero', 1.93)]
2026-11-23 20:33:39,357 INFO CONFIDENCE 0.61 (medium)
2026-11-23 20:33:39,415 INFO Loaded 18 songs and 8 knowledge notes
2026-11-23 20:33:39,415 INFO REQUEST "what's the weather tomorrow?"
2026-11-23 20:33:39,415 INFO RETRIEVED notes: none
2026-11-23 20:33:39,419 INFO PROFILE {} (sources: {})
2026-11-23 20:33:39,419 WARNING REFUSED (no music signal)
```

## Design Decisions

- **Retrieval over keyword notes instead of embeddings.** With 8 short notes, a keyword index is fast, needs no API and is easy to debug: the log shows exactly which note matched and why. Trade-off: it misses synonyms that are not listed (see Testing Summary: "asleep").
- **Explicit words win over retrieved suggestions.** If the user says "hip-hop for the gym", the workout note must not override the genre with pop. Retrieval only fills gaps.
- **Reuse the Project 3 scorer.** The ranking is already explainable and tested; 2.0 adds understanding *around* it instead of replacing it.
- **The LLM only explains, it never chooses.** Songs are selected by deterministic code, and Gemini receives only those songs and the retrieved notes. This keeps recommendations reproducible and makes hallucinated songs easy to detect and reject.
- **Offline by default.** All evidence in this README is reproducible without an API key; the LLM is an optional layer with a safe fallback.
- **Confidence = 0.4 x profile completeness + 0.6 x match quality.** Simple and explainable, but it measures how well the request matched the catalog, not whether the user will actually like the songs.

## Testing Summary

**Automated tests:** 17/17 pass (6 from Project 3, 11 new). They cover retrieval, profile building, explicit-vs-retrieved priority, input refusals, the missing-genre warning, confidence bounds, and LLM validation using a fake client (a grounded answer is accepted, an answer naming an unrecommended song is rejected, an API error falls back to the template).

```
tests/test_assistant.py ...........                                      [ 64%]
tests/test_recommender.py ......                                         [100%]

============================== 17 passed in 0.06s ==============================
```

**Evaluation harness** (`python -m src.evaluate`, saved in [`assets/evaluation_results.txt`](assets/evaluation_results.txt)):

```
=== VibeFinder 2.0 (with RAG) ===
Request                                    Result Conf  Top song / outcome
----------------------------------------------------------------------------------------------------
chill music to study for my exams          PASS   0.99  Library Rain (lofi)
something upbeat for the gym               PASS   0.98  Gym Hero (pop)
help me fall asleep tonight                PASS   0.86  Spacewalk Thoughts (ambient)
I'm sad, it's raining and I miss home      PASS   0.99  Last Train Home (folk)
songs for a road trip this summer          PASS   0.95  Dusty Back Roads (country)
romantic dinner date playlist              PASS   0.98  Velvet Promises (r&b)
I'm so angry I want to scream              PASS   1.00  Iron Collapse (metal)
happy pop songs                            PASS   0.67  Sunrise City (pop)
some hip-hop please                        PASS   0.40  Block Party Anthem (hip hop)
k-pop for a party with friends             PASS   0.61  Neon Euphoria (edm)
what's the weather tomorrow?               PASS   -     refused
(empty)                                    PASS   -     refused
music music music music music music musi   PASS   -     refused

13/13 passed | average confidence on answered requests: 0.84

=== Baseline: same system WITHOUT retrieval ===
Request                                    Result Conf  Top song / outcome
----------------------------------------------------------------------------------------------------
chill music to study for my exams          PASS   0.27  Midnight Coding (lofi)
something upbeat for the gym               PASS   0.33  Block Party Anthem (hip hop)
help me fall asleep tonight                FAIL   -     refused (should answer)
I'm sad, it's raining and I miss home      PASS   0.27  Last Train Home (folk)
songs for a road trip this summer          FAIL   -     refused (should answer)
romantic dinner date playlist              PASS   0.27  Velvet Promises (r&b)
I'm so angry I want to scream              FAIL   -     refused (should answer)
happy pop songs                            PASS   0.67  Sunrise City (pop)
some hip-hop please                        PASS   0.40  Block Party Anthem (hip hop)
k-pop for a party with friends             PASS   0.00  Sunrise City (pop)
what's the weather tomorrow?               PASS   -     refused
(empty)                                    PASS   -     refused
music music music music music music musi   PASS   -     refused

10/13 passed | average confidence on answered requests: 0.32
```

**What worked:** with retrieval, 13/13 cases pass and the average confidence on answered requests is 0.84; without retrieval, only 10/13 pass and confidence drops to 0.32. Activity-style requests ("road trip", "so angry") are refused without RAG because they contain no genre or mood word.

These are automated checks against expected outputs, not a human-preference evaluation; they do not show whether listeners like the recommendations.

**What didn't work at first:** the first run was 12/13. "help me fall asleep tonight" was refused because the sleep note listed "sleep" but not "asleep". I added `asleep` and `nap` to its keywords and it passed. This is the main weakness of keyword retrieval: it only knows the words someone wrote down.

**What I learned:** the baseline can look like it passes while being meaningless. Without RAG, "k-pop for a party" scored every song 0.00 and returned Sunrise City only because it is first in the CSV; it passed the check by luck. Confidence scores made this visible. Explicit-genre requests like "some hip-hop please" get *low* confidence (0.40) because mood and energy are unknown, which is honest but shows that confidence measures profile completeness, not user satisfaction.

## Reflection

This project taught me that the AI part of a system is often the smallest part. Most of the reliability came from the code around it: retrieval that decides what the system is allowed to know, guardrails that decide when it should stay quiet, and tests that prove those decisions hold. The responsible-AI reflection, my collaboration with AI and the system's limitations are documented in [`model_card.md`](model_card.md).

## What this project says about me as an AI engineer

I build AI features around clear data boundaries, explainable decisions and checks for failure—not just fluent output. VibeFinder shows that I can extend an existing recommender with retrieval, preserve its deterministic ranking, validate generated explanations and compare the system with a baseline. It also reflects that I treat confidence and automated scores as evidence, not proof that users are satisfied.

GitHub: [VibeFinder 2.0](https://github.com/DanielSureda/applied-ai-system-project)

Presentation: [PowerPoint slides](docs/presentation.pptx) · [6-minute presentation with demo and speaker notes](docs/presentation.md)

## Repository Structure

```
src/assistant.py       pipeline: guardrails, profile, confidence, explanation
src/knowledge.py       knowledge notes loader + keyword retriever (RAG)
src/llm.py             optional Gemini explainer
src/recommender.py     Project 3 scoring and ranking
src/main.py            CLI;  src/evaluate.py: evaluation harness;  src/simulation.py: Project 3 runner
data/songs.csv         18-song catalog;  data/knowledge/: 8 retrieval notes
tests/                 pytest suite
diagrams/architecture.mmd   system diagram (Mermaid source)
assets/                diagram PNG, sample runs, evaluation and test outputs, log excerpt
model_card.md          responsible-AI reflection;  ai_interactions.md: stretch features
```
