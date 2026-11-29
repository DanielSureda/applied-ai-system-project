"""Tests for VibeFinder 2.0: retrieval, profile building, guardrails and LLM validation."""

from src.assistant import VibeFinderAssistant
from src.knowledge import KnowledgeRetriever, load_notes


class FakeLLM:
    """Stands in for Gemini so tests are offline and deterministic."""

    def __init__(self, answer=None, error=None):
        self.answer, self.error = answer, error

    def explain(self, request, result):
        if self.error:
            raise self.error
        return self.answer


def test_retriever_finds_study_note():
    notes = KnowledgeRetriever(load_notes()).retrieve("music for studying for exams")
    assert notes[0].name == "studying.md"


def test_retriever_returns_nothing_for_unrelated_text():
    assert KnowledgeRetriever(load_notes()).retrieve("what's the weather tomorrow") == []


def test_retrieval_fills_profile_from_note():
    result = VibeFinderAssistant().run("chill music to study")
    assert result.profile["mood"] == "chill"            # explicit word wins
    assert result.profile["genre"] == "lofi"            # filled in by the knowledge note
    assert "knowledge note" in result.sources["genre"]


def test_explicit_genre_beats_note_suggestion():
    result = VibeFinderAssistant().run("hip-hop for the gym")
    assert result.profile["genre"] == "hip hop"
    assert result.recommendations[0][0]["genre"] == "hip hop"


def test_empty_and_long_requests_are_refused():
    assistant = VibeFinderAssistant()
    assert assistant.run("").refused
    assert assistant.run("x" * 400).refused


def test_non_music_request_is_refused():
    assert VibeFinderAssistant().run("what's the weather tomorrow?").refused


def test_missing_genre_gives_warning():
    result = VibeFinderAssistant().run("k-pop for a party")
    assert any("k-pop" in w for w in result.warnings)


def test_confidence_is_between_0_and_1():
    result = VibeFinderAssistant().run("happy pop songs")
    assert 0 <= result.confidence <= 1


def test_grounded_llm_answer_is_accepted():
    assistant = VibeFinderAssistant()
    top = assistant.run("chill music to study").recommendations[0][0]["title"]
    assistant.llm_client = FakeLLM(f"Start with {top}, it is calm and steady.")
    result = assistant.run("chill music to study")
    assert result.used_llm and top in result.message


def test_llm_answer_with_unrecommended_song_is_rejected():
    assistant = VibeFinderAssistant(llm_client=FakeLLM("Try Iron Collapse, it is perfect for studying."))
    result = assistant.run("chill music to study")
    assert not result.used_llm
    assert "Iron Collapse" not in result.message
    assert any("rejected" in w for w in result.warnings)


def test_llm_error_falls_back_to_template():
    assistant = VibeFinderAssistant(llm_client=FakeLLM(error=ConnectionError("no network")))
    result = assistant.run("chill music to study")
    assert not result.refused and not result.used_llm
    assert "Library Rain" in result.message
