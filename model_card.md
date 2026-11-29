# Model Card: VibeFinder 2.0

## 1. Model Name and Base Project

**VibeFinder 2.0**, a grounded music assistant. It extends my Module 3 project **"Music Recommender Simulation" (VibeFinder 1.0)**, a rule-based recommender that scored an 18-song catalog against a hand-written taste profile.

## 2. Intended Use and Non-Intended Use

**Intended use:** suggest a few songs from a small catalog for a situation or mood described in plain English, and explain why. It is a learning project to show retrieval, guardrails and evaluation in a small, transparent system.

**Not intended for:** real users or a real music service, judging someone's emotional state, mental-health support (it treats "sad" as a music preference, not a signal to act on), or catalogs and languages beyond the small English set it was built and tested on.

## 3. How It Works

1. Input checks reject empty or overly long requests.
2. A keyword retriever finds knowledge notes that match the request (e.g. "study" → *Studying and focus*).
3. Explicit words in the request (genre, mood, "upbeat", "acoustic") are used first; the top note fills in the rest of the taste profile.
4. If there is no music signal at all, the system refuses.
5. The Project 3 scoring rule ranks the catalog (+2 genre, +1 mood, up to +1.5 energy closeness, up to +0.5 acoustic).
6. A confidence score (0-1) combines profile completeness and how close the top song is to a perfect match.
7. The answer is a template built from the songs, scoring reasons and the retrieved note. Optionally, Gemini writes it from that same data, and the output is rejected if it names any song that was not recommended.

## 4. Data

- `data/songs.csv`: 18 fictional songs, one or two per genre (lofi has 3, pop 2), each with genre, mood, energy, tempo, valence, danceability and acousticness.
- `data/knowledge/`: 8 notes I wrote about listening situations (studying, workout, sleep, party, sad/rainy day, road trip, date night, anger), each with keywords, suggested genre/mood/energy/acoustic and a short explanation.

## 5. Limitations and Biases

- **Keyword retrieval only knows the words in the notes.** "help me fall asleep" was refused until I added "asleep". Any phrasing the notes do not list (other languages, slang, typos) is missed or refused.
- **The notes encode my own assumptions** about what fits a situation: workout → intense pop, sad → acoustic folk, party → EDM. Someone who works out to classical or wants upbeat music when sad gets results that ignore that unless they say so explicitly.
- **The catalog is tiny and skewed.** Many genres have one song, and genres like k-pop, reggaeton or flamenco are missing entirely. Fans of those genres always get a warning and weaker matches, so the system serves some listeners much better than others.
- **Exact genre labels:** "indie pop" is not "pop", so the Project 3 filter-bubble effect (genre dominates the score) is still there.
- **Confidence measures match quality, not satisfaction.** "some hip-hop please" gets 0.40 (*low*) even though the top song is exactly hip hop, because mood and energy were not given.

## 6. Misuse and How It Is Prevented

- **Using it as an emotional or mental-health tool:** a request like "I'm sad" is only mapped to a music style; the system does not give advice or claim to understand feelings. The model card states this is not an intended use. A real product would need to detect distress and point to real support instead of only playing sad songs.
- **Hallucinated or promoted content in LLM mode:** Gemini cannot add songs, because the output guardrail rejects any answer that mentions songs outside the recommended list, and the system falls back to the verified template.
- **Prompt injection or junk input:** requests over 300 characters are refused, and the LLM never decides which songs are chosen, so a malicious request can at most change the wording of an explanation that is then validated.
- **Silent failures:** every step is logged to `logs/vibefinder.log`, and API errors fall back to the template with a visible warning.

## 7. Evaluation and What Surprised Me

- **Automated tests:** 17/17 pass, covering retrieval, profile priority, refusals, warnings, confidence bounds and LLM validation (with a fake LLM).
- **Evaluation harness:** 13/13 requests pass with retrieval (average confidence 0.84) vs 10/13 without retrieval (0.32). The first run was 12/13 because of the missing "asleep" keyword.
- **Surprise 1:** without retrieval, "k-pop for a party" scored every song 0.00 and still "passed", because Sunrise City (pop) happened to be first in the CSV. A passing test can hide a meaningless result; the confidence score was what exposed it.
- **Surprise 2:** a few plain-text notes changed the system more than any change to the scoring weights in Project 3. Activity requests ("road trip", "so angry") went from refused to correct answers just by giving the system something to retrieve.

## 8. Collaboration with AI

I used an AI assistant to plan the architecture, draft code and tests, and help with the documentation. I checked the implementation by running the CLI, the tests and the evaluation script.

- **Suggestion I accepted:** keep the LLM out of the decision. The AI suggested that songs be chosen only by the existing deterministic scorer, and that Gemini only receives the retrieved notes plus the chosen songs and writes the explanation, with a validator that rejects any answer mentioning other songs. I accepted it because it keeps results reproducible, makes hallucinated songs easy to detect, and lets the whole project run and be graded without an API key. I verified it with `test_llm_answer_with_unrecommended_song_is_rejected`.
- **Suggestion I did not accept as written:** the first version of the knowledge notes put "working out" in the workout note and "working" in the studying note. With word-level matching, "working out at the gym" would also hit the study note. I removed the overlapping keywords instead of adding more complex phrase matching, which would have been over-engineered for 8 notes. I also extended the sleep note with "asleep" after the evaluation showed a refusal, rather than lowering the refusal threshold, because a looser threshold would also let non-music questions through.

## 9. Ideas for Improvement

1. Replace keyword retrieval with embeddings so synonyms and other phrasings ("fall asleep", "doze off") match without hand-written keywords.
2. Let users set several genres or moods and add partial genre matching ("indie pop" close to "pop").
3. Collect real feedback (likes/skips) to evaluate whether recommendations actually satisfy users, not just whether they match the request.
