# AI Interactions Log

## Stretch features attempted

| Stretch feature | Evidence |
|-----------------|----------|
| **RAG Enhancement** (custom knowledge documents) | The retriever searches 8 custom knowledge notes (`data/knowledge/*.md`); the separate 18-song catalog (`data/songs.csv`) is then ranked using the existing recommender. Before/after comparison: README "Testing Summary" and `assets/evaluation_results.txt` (13/13 with RAG vs 10/13 without; average confidence 0.84 vs 0.32). |
| **Test Harness / Evaluation Script** | `python -m src.evaluate` runs 13 predefined requests twice (with and without retrieval) and prints PASS/FAIL, confidence per request and a summary. Output saved in `assets/evaluation_results.txt`. |

## How AI was used while building the project

**Tasks given to an AI assistant**
- Turn the Project 3 recommender into a natural-language assistant with retrieval, without replacing the existing scoring rule.
- Write the knowledge notes, the evaluation cases and the pytest tests (including a fake LLM so the tests run offline).
- Draft the Mermaid architecture diagram.

**What I verified or fixed manually**
- Ran `python -m src.main` on each sample request and read the "from request / from knowledge note" lines to check that retrieval was actually changing the profile.
- Ran `python -m src.evaluate`. The first run failed on "help me fall asleep tonight" (refused), because the sleep note did not list "asleep". Added `asleep` and `nap` and re-ran: 13/13.
- Checked the keyword lists for overlaps between notes: "working out" (workout) and "working" (studying) would have sent workout requests to the study note, so those keywords were removed.
- Confirmed that `--llm` without an API key prints a warning and still answers in offline mode.
