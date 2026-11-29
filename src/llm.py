"""
Optional Gemini client (the "G" in RAG).

It only receives what the retriever and recommender already found: the
retrieved knowledge notes and the scored songs. The assistant validates the
answer afterwards and falls back to the template if it is not grounded.
"""

import os

GEMINI_MODEL_NAME = "gemini-flash-lite-latest"


class GeminiExplainer:
    def __init__(self, api_key=None):
        api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("Missing GEMINI_API_KEY. Run without --llm or add the key to .env.")
        from google import genai  # imported here so offline mode does not need the package

        self.client = genai.Client(api_key=api_key)

    def build_prompt(self, request, result):
        """Prompt that contains only retrieved context and recommended songs."""
        notes = "\n".join(f"- {n.title}: {n.text}" for n in result.notes) or "- (no notes retrieved)"
        songs = "\n".join(
            f"{i}. {s['title']} by {s['artist']} (genre {s['genre']}, mood {s['mood']}, "
            f"energy {s['energy']}) - scoring reasons: {why}"
            for i, (s, _, why) in enumerate(result.recommendations, 1)
        )
        return f"""You are VibeFinder, a music assistant. Explain the recommendations below to the user.

User request: {request}

Retrieved context notes:
{notes}

Recommended songs (already chosen and ranked by the system):
{songs}

Rules:
- Mention ONLY the songs listed above, in the same order. Never suggest other songs or artists.
- For each song, give one short sentence on why it fits the request, using the scoring reasons and context notes.
- Do not invent facts about the songs (no lyrics, release years, or chart positions).
- Keep the whole answer under 120 words.
"""

    def explain(self, request, result):
        response = self.client.models.generate_content(
            model=GEMINI_MODEL_NAME, contents=self.build_prompt(request, result)
        )
        return (response.text or "").strip()
