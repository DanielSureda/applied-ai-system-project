"""
VibeFinder 2.0 assistant: natural-language request -> grounded recommendations.

Pipeline (see diagrams/architecture.mmd):
  1. Input guardrails      reject empty / too long / non-music requests
  2. Retrieve (RAG)        find knowledge notes that match the request
  3. Build taste profile   explicit words in the request + suggestions from the notes
  4. Recommend             score every catalog song with the Project 3 scoring rule
  5. Confidence score      how complete the profile is + how well the top song matches
  6. Explain               template answer, or Gemini answer grounded in the same data
  7. Output guardrail      reject an LLM answer that mentions songs we did not recommend
"""

import logging
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from src.knowledge import KnowledgeRetriever, Note, load_notes
from src.recommender import WEIGHTS, load_songs, recommend_songs

logger = logging.getLogger("vibefinder")

MAX_REQUEST_CHARS = 300

# Ways people name genres that the catalog stores differently.
GENRE_SYNONYMS = {
    "lo-fi": "lofi", "lo fi": "lofi", "hiphop": "hip hop", "hip-hop": "hip hop", "rap": "hip hop",
    "electronic": "edm", "techno": "edm", "house": "edm", "rnb": "r&b", "r and b": "r&b",
    "indie": "indie pop", "piano": "classical", "orchestra": "classical",
}

# Genres people ask for that this catalog does not have (used for an honest warning).
MISSING_GENRES = ["k-pop", "kpop", "reggaeton", "salsa", "flamenco", "opera", "blues", "punk",
                  "latin", "bachata", "afrobeats", "gospel", "trap"]

HIGH_ENERGY_WORDS = ["high energy", "energetic", "upbeat", "fast", "loud", "hype", "pumped"]
LOW_ENERGY_WORDS = ["low energy", "calm", "slow", "soft", "quiet", "mellow", "gentle"]


@dataclass
class Result:
    """Everything the assistant decided for one request (also used by tests and evaluation)."""

    request: str
    refused: bool = False
    message: str = ""
    profile: Dict = field(default_factory=dict)
    sources: Dict[str, str] = field(default_factory=dict)
    notes: List[Note] = field(default_factory=list)
    recommendations: List = field(default_factory=list)
    confidence: float = 0.0
    confidence_label: str = ""
    warnings: List[str] = field(default_factory=list)
    used_llm: bool = False


def find_phrase(text: str, phrase: str) -> bool:
    """True if phrase appears in text as whole word(s)."""
    return re.search(r"(?<![a-z0-9&-])" + re.escape(phrase) + r"(?![a-z0-9&-])", text) is not None


class VibeFinderAssistant:
    def __init__(self, songs_path="data/songs.csv", knowledge_path="data/knowledge", llm_client=None,
                 use_retrieval=True):
        self.songs = load_songs(songs_path)
        self.retriever = KnowledgeRetriever(load_notes(knowledge_path))
        self.llm_client = llm_client
        self.use_retrieval = use_retrieval  # False = "before RAG" baseline used in evaluation
        self.genres = sorted({s["genre"] for s in self.songs}, key=len, reverse=True)
        self.moods = sorted({s["mood"] for s in self.songs})
        self.titles = [s["title"] for s in self.songs]
        logger.info("Loaded %d songs and %d knowledge notes", len(self.songs), len(self.retriever.notes))

    # ------------------------------------------------------------------
    # Step 1: input guardrails
    # ------------------------------------------------------------------
    def check_input(self, request: str) -> Optional[str]:
        """Return a refusal message if the request cannot be handled, else None."""
        if request is None or not request.strip():
            return "Please describe what you want to listen to (an activity, a mood or a genre)."
        if len(request) > MAX_REQUEST_CHARS:
            return f"Your request is too long ({len(request)} characters). Please keep it under {MAX_REQUEST_CHARS}."
        return None

    # ------------------------------------------------------------------
    # Steps 2-3: retrieval + taste profile
    # ------------------------------------------------------------------
    def build_profile(self, request: str, notes: List[Note]):
        """Combine explicit words in the request with the top retrieved note. Explicit words win."""
        text = request.lower()
        profile: Dict = {}
        sources: Dict[str, str] = {}
        warnings: List[str] = []

        # Explicit genre (synonyms first, then catalog genres, longest first: "indie pop" before "pop").
        for phrase, genre in GENRE_SYNONYMS.items():
            if find_phrase(text, phrase):
                profile["genre"], sources["genre"] = genre, f'request ("{phrase}")'
                break
        if "genre" not in profile:
            for genre in self.genres:
                if find_phrase(text, genre):
                    profile["genre"], sources["genre"] = genre, "request"
                    break
        for genre in MISSING_GENRES:
            if find_phrase(text, genre):
                warnings.append(f'The catalog has no "{genre}" songs, so results rely on mood and energy only.')
                profile.setdefault("genre", genre)
                sources.setdefault("genre", "request (not in catalog)")
                break

        # Explicit mood.
        for mood in self.moods:
            if find_phrase(text, mood):
                profile["mood"], sources["mood"] = mood, "request"
                break

        # Explicit energy and acoustic preference.
        if any(find_phrase(text, w) for w in HIGH_ENERGY_WORDS):
            profile["energy"], sources["energy"] = 0.85, "request (high-energy words)"
        elif any(find_phrase(text, w) for w in LOW_ENERGY_WORDS):
            profile["energy"], sources["energy"] = 0.3, "request (low-energy words)"
        if find_phrase(text, "acoustic"):
            profile["likes_acoustic"], sources["likes_acoustic"] = True, "request"

        # Fill the gaps from the best retrieved note (this is where retrieval changes the result).
        if notes:
            top = notes[0]
            mapping = {"genre": "genre", "mood": "mood", "energy": "energy", "acoustic": "likes_acoustic"}
            for note_key, profile_key in mapping.items():
                if profile_key not in profile and note_key in top.suggests:
                    profile[profile_key] = top.suggests[note_key]
                    sources[profile_key] = f"knowledge note: {top.title}"

        return profile, sources, warnings

    # ------------------------------------------------------------------
    # Step 5: confidence
    # ------------------------------------------------------------------
    def confidence(self, profile: Dict, top_score: float):
        """0.4 * profile completeness + 0.6 * how close the top song is to a perfect match."""
        known_genre = profile.get("genre") in self.genres
        coverage = (known_genre + ("mood" in profile) + ("energy" in profile)) / 3
        max_score = WEIGHTS["genre"] + WEIGHTS["mood"] + WEIGHTS["energy"]
        if "likes_acoustic" in profile:
            max_score += WEIGHTS["acoustic"]
        value = round(0.4 * coverage + 0.6 * min(top_score / max_score, 1.0), 2)
        label = "high" if value >= 0.75 else "medium" if value >= 0.5 else "low"
        return value, label

    # ------------------------------------------------------------------
    # Steps 6-7: explanation + output guardrail
    # ------------------------------------------------------------------
    def template_answer(self, result: Result) -> str:
        """Deterministic answer built only from retrieved notes and scored songs."""
        p = result.profile
        lines = [f'Recommendations for: "{result.request}"']
        shown = {k: v for k, v in p.items()}
        lines.append("Interpreted as: " + ", ".join(f"{k}={v}" for k, v in shown.items()))
        for key, source in result.sources.items():
            lines.append(f"  - {key} from {source}")
        lines.append("")
        for rank, (song, score, why) in enumerate(result.recommendations, 1):
            lines.append(f"{rank}. {song['title']} by {song['artist']} [{song['genre']}, {song['mood']}] score {score:.2f}")
            lines.append(f"   Because: {why}")
        if result.notes:
            lines.append("")
            lines.append(f"Context ({result.notes[0].title}): {result.notes[0].text}")
        return "\n".join(lines)

    def validate_llm_answer(self, answer: str, result: Result) -> Optional[str]:
        """Return a reason to reject the LLM answer, or None if it is grounded."""
        if not answer or not answer.strip():
            return "empty answer"
        if len(answer) > 1500:
            return "answer too long"
        recommended = {song["title"] for song, _, _ in result.recommendations}
        for title in self.titles:
            if title not in recommended and title.lower() in answer.lower():
                return f'mentions "{title}", which was not recommended'
        top_title = result.recommendations[0][0]["title"]
        if top_title.lower() not in answer.lower():
            return f'does not mention the top recommendation "{top_title}"'
        return None

    # ------------------------------------------------------------------
    # Full pipeline
    # ------------------------------------------------------------------
    def run(self, request: str, k: int = 3) -> Result:
        result = Result(request=request or "")
        logger.info("REQUEST %r", request)

        refusal = self.check_input(request)
        if refusal:
            result.refused, result.message = True, refusal
            logger.warning("REFUSED (input guardrail): %s", refusal)
            return result

        result.notes = self.retriever.retrieve(request) if self.use_retrieval else []
        logger.info("RETRIEVED notes: %s", [(n.name, n.score) for n in result.notes] or "none")

        result.profile, result.sources, result.warnings = self.build_profile(request, result.notes)
        logger.info("PROFILE %s (sources: %s)", result.profile, result.sources)

        if not result.profile:
            result.refused = True
            result.message = ("I could not find a genre, mood, energy level or activity in your request. "
                              "Try something like 'chill music to study' or 'upbeat pop for the gym'.")
            logger.warning("REFUSED (no music signal)")
            return result

        result.recommendations = recommend_songs(result.profile, self.songs, k=k)
        logger.info("RECOMMENDED %s", [(s["title"], sc) for s, sc, _ in result.recommendations])

        result.confidence, result.confidence_label = self.confidence(result.profile, result.recommendations[0][1])
        if result.confidence_label == "low":
            result.warnings.append("Low confidence: the request matched the catalog only weakly.")
        logger.info("CONFIDENCE %.2f (%s)", result.confidence, result.confidence_label)

        result.message = self.template_answer(result)
        if self.llm_client is not None:
            try:
                answer = self.llm_client.explain(request, result)
                problem = self.validate_llm_answer(answer, result)
                if problem:
                    logger.warning("LLM answer rejected (%s); using template answer", problem)
                    result.warnings.append(f"AI explanation rejected ({problem}); showing the verified template instead.")
                else:
                    result.message, result.used_llm = answer, True
                    logger.info("LLM answer accepted")
            except Exception as exc:  # network errors, quota, bad key...
                logger.error("LLM call failed: %s: %s", type(exc).__name__, exc)
                result.warnings.append("AI explanation unavailable; showing the template answer.")
        return result
