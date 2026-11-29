# VibeFinder 2.0 — 6-minute presentation

Use the slide headings as slide titles. The notes under each slide are a short speaking script. Total speaking time is about six minutes, including the live demo.

## Slide 1 — A music assistant that can explain itself (0:30)

- VibeFinder 2.0: a grounded music assistant built on my Module 3 recommender.
- It takes a plain-language request, recommends songs from a small catalog and explains its choices.
- The main question: how can a system be helpful without pretending to know more than it does?

**Speaker notes:**

I started with a content-based recommender that expected a Python profile. I extended it so someone can describe a situation like studying or working out, while keeping the original scoring logic visible and testable.

## Slide 2 — From a profile to a real request (0:45)

- VibeFinder 1.0 needed explicit genre, mood and energy values.
- VibeFinder 2.0 interprets natural language and retrieves context from eight knowledge notes.
- Explicit preferences take priority; retrieved context fills only missing fields.

**Speaker notes:**

The original system ranked 18 fictional songs using genre, mood, energy and acousticness. The new system adds a retrieval layer instead of replacing that scorer. That keeps the extension understandable and preserves what already worked.

## Slide 3 — The grounded pipeline (1:00)

- Input guardrail → keyword retriever → profile builder → Project 3 scorer.
- Confidence and warnings make uncertainty visible.
- Gemini is optional and only explains already-selected songs; output validation protects the response.
- Offline mode is the default.

**Speaker notes:**

The retriever searches the custom notes. Then the profile builder combines explicit words from the request with any missing suggestions from the best note. If there is no music signal, the system refuses. The deterministic recommender chooses songs; Gemini cannot choose or add them. If its explanation fails validation or the API is unavailable, the template response is used.

## Slide 4 — Live demo (1:15)

Run:

```bash
python -m src.main "chill music to study for my exams"
```

Show:

- The request's explicit mood and the study note's inferred genre, energy and acoustic preference.
- Ranked songs with per-feature reasons and confidence.
- Then run a refusal case:

```bash
python -m src.main "what's the weather tomorrow?"
```

**Speaker notes:**

In the study example, “chill” comes from the request while the knowledge note supplies lofi and low energy. The output shows those sources, explains each recommendation and reports confidence. The weather request has no music signal, so the system declines instead of inventing a playlist.

## Slide 5 — Reliability evidence (1:00)

- 17 automated tests pass, including guardrails and rejected LLM output.
- Evaluation harness: 13/13 expected outcomes with RAG.
- Baseline without retrieval: 10/13.
- Mean confidence on answered requests: 0.84 with RAG vs 0.32 without it.

**Speaker notes:**

The comparison shows that retrieval helps with activity requests that contain no explicit genre or mood. It also exposed a missing “asleep” keyword, which I added. These are automated checks against expected outcomes, not a measure of whether real listeners like the songs.

## Slide 6 — Trade-offs and lessons (1:00)

- Keyword retrieval is simple, fast and inspectable—but misses unlisted synonyms.
- A tiny, fictional catalog limits coverage; missing genres receive warnings.
- Confidence measures profile completeness and match quality, not user satisfaction.
- Guardrails and tests are part of the AI system, not an afterthought.

**Speaker notes:**

The most useful lesson was that high scores can be misleading. Without retrieval, the baseline sometimes passed even when every song had a zero score. I also learned that transparent scoring makes design choices—and their biases—easier to find, but does not make the catalog representative.

## Slide 7 — What I would improve next (0:30)

- Add broader catalog coverage and feedback from real listeners.
- Improve retrieval beyond hand-written keywords.
- Keep explanations grounded and evaluation honest as the system grows.

**Speaker notes:**

This project shows how I approach AI engineering: ground outputs in inspectable data, constrain generative behavior, test failure cases and communicate limitations. The next step is not simply a larger model; it is better coverage and meaningful user feedback.
