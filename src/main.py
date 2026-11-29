"""
VibeFinder 2.0 command line interface.

Examples (run from the project root):
    python -m src.main "chill music to study for my exams"
    python -m src.main --llm "something upbeat for the gym"
    python -m src.main            # interactive mode
"""

import argparse
import logging
import os

from src.assistant import VibeFinderAssistant

LOG_PATH = os.path.join("logs", "vibefinder.log")


def setup_logging() -> None:
    """Write a detailed log of every step to logs/vibefinder.log."""
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        filename=LOG_PATH,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )


def print_result(result) -> None:
    print("=" * 72)
    if result.refused:
        print(f'Request: "{result.request}"')
        print(f"[GUARDRAIL] {result.message}")
        return
    print(result.message)
    print()
    print(f"Confidence: {result.confidence:.2f} ({result.confidence_label})"
          + ("  |  explanation written by Gemini (validated)" if result.used_llm else ""))
    for warning in result.warnings:
        print(f"[WARNING] {warning}")


def make_llm_client():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    from src.llm import GeminiExplainer
    try:
        return GeminiExplainer()
    except RuntimeError as exc:
        print(f"[WARNING] {exc} Continuing in offline mode.")
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="VibeFinder 2.0: describe a vibe, get grounded song picks.")
    parser.add_argument("request", nargs="*", help="what you want to listen to")
    parser.add_argument("--llm", action="store_true", help="use Gemini to write the explanation")
    parser.add_argument("-k", type=int, default=3, help="number of songs (default 3)")
    args = parser.parse_args()

    setup_logging()
    assistant = VibeFinderAssistant(llm_client=make_llm_client() if args.llm else None)

    if args.request:
        print_result(assistant.run(" ".join(args.request), k=args.k))
        return

    print("VibeFinder 2.0 - describe what you want to hear (empty line to quit).")
    while True:
        try:
            request = input("\nYou: ").strip()
        except EOFError:
            break
        if not request:
            break
        print_result(assistant.run(request, k=args.k))


if __name__ == "__main__":
    main()
