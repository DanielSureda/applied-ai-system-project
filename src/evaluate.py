"""
Evaluation harness for VibeFinder 2.0.

Runs a fixed set of requests through the assistant twice (with and without
retrieval), checks each result against an expectation, and prints a pass/fail
summary with confidence scores. Run from the project root:

    python -m src.evaluate
"""

import logging

from src.assistant import VibeFinderAssistant

# expect: "refuse", or the set of genres the #1 song is allowed to have.
# warn:   True if the system should print a warning for this request.
CASES = [
    {"request": "chill music to study for my exams", "expect": {"lofi", "ambient", "jazz", "classical"}},
    {"request": "something upbeat for the gym", "expect": {"pop", "edm", "hip hop", "metal", "rock"}},
    {"request": "help me fall asleep tonight", "expect": {"ambient", "classical"}},
    {"request": "I'm sad, it's raining and I miss home", "expect": {"folk"}},
    {"request": "songs for a road trip this summer", "expect": {"country", "indie pop", "reggae", "synthwave"}},
    {"request": "romantic dinner date playlist", "expect": {"r&b", "jazz"}},
    {"request": "I'm so angry I want to scream", "expect": {"metal", "rock"}},
    {"request": "happy pop songs", "expect": {"pop"}},
    {"request": "some hip-hop please", "expect": {"hip hop"}},
    {"request": "k-pop for a party with friends", "expect": {"edm", "hip hop", "pop"}, "warn": True},
    {"request": "what's the weather tomorrow?", "expect": "refuse"},
    {"request": "", "expect": "refuse"},
    {"request": "music " * 80, "expect": "refuse"},
]


def check(case, result):
    """Return (passed, detail) for one case."""
    if case["expect"] == "refuse":
        return result.refused, "refused" if result.refused else "answered (should refuse)"
    if result.refused:
        return False, "refused (should answer)"
    top = result.recommendations[0][0]
    ok = top["genre"] in case["expect"]
    if case.get("warn") and not result.warnings:
        return False, f"{top['title']} ({top['genre']}) but no warning"
    return ok, f"{top['title']} ({top['genre']})"


def run(use_retrieval):
    assistant = VibeFinderAssistant(use_retrieval=use_retrieval)
    rows, passed, confidences = [], 0, []
    for case in CASES:
        result = assistant.run(case["request"])
        ok, detail = check(case, result)
        passed += ok
        if not result.refused:
            confidences.append(result.confidence)
        conf = "-" if result.refused else f"{result.confidence:.2f}"
        rows.append((case["request"][:40] or "(empty)", "PASS" if ok else "FAIL", conf, detail))
    return rows, passed, confidences


def print_table(title, rows, passed, confidences):
    print(title)
    print(f"{'Request':<42} {'Result':<6} {'Conf':<5} Top song / outcome")
    print("-" * 100)
    for request, status, conf, detail in rows:
        print(f"{request:<42} {status:<6} {conf:<5} {detail}")
    avg = sum(confidences) / len(confidences) if confidences else 0
    print(f"\n{passed}/{len(rows)} passed | average confidence on answered requests: {avg:.2f}\n")


def main():
    logging.basicConfig(level=logging.CRITICAL)  # keep the evaluation output clean
    rows, passed, conf = run(use_retrieval=True)
    print_table("=== VibeFinder 2.0 (with RAG) ===", rows, passed, conf)
    rows_b, passed_b, conf_b = run(use_retrieval=False)
    print_table("=== Baseline: same system WITHOUT retrieval ===", rows_b, passed_b, conf_b)


if __name__ == "__main__":
    main()
