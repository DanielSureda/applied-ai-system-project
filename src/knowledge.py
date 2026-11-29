"""
Knowledge base + retriever (the "R" in RAG).

Each note in data/knowledge/*.md describes a listening situation (studying,
workout, sleep...). It has:
  - a title line           "# Studying and focus"
  - a keywords line        "keywords: study, homework, focus, ..."
  - a suggests line        "suggests: genre=lofi, mood=focused, energy=0.38, acoustic=true"
  - free text              a short explanation used to justify recommendations

The retriever turns a natural-language request into the notes that best match it.
"""

import glob
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List

SUFFIXES = ("ing", "ed", "es", "s")


def stem(word: str) -> str:
    """Very small stemmer so 'studying' matches 'study' and 'parties' matches 'party'."""
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    for suffix in SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def tokenize(text: str) -> List[str]:
    """Lowercase, split into words, stem."""
    return [stem(w) for w in re.findall(r"[a-z0-9&]+", text.lower())]


@dataclass
class Note:
    """One knowledge note about a listening situation."""

    name: str
    title: str
    keywords: List[str]
    suggests: Dict[str, object]
    text: str
    score: int = field(default=0, compare=False)


def parse_suggests(line: str) -> Dict[str, object]:
    """Parse 'genre=lofi, mood=focused, energy=0.38, acoustic=true' into a typed dict."""
    result: Dict[str, object] = {}
    for part in line.split(","):
        if "=" not in part:
            continue
        key, value = (p.strip() for p in part.split("=", 1))
        if key == "energy":
            result[key] = float(value)
        elif key == "acoustic":
            result[key] = value.lower() == "true"
        else:
            result[key] = value.lower()
    return result


def load_notes(folder: str = "data/knowledge") -> List[Note]:
    """Load every .md note in the folder."""
    notes = []
    for path in sorted(glob.glob(os.path.join(folder, "*.md"))):
        with open(path, encoding="utf-8") as f:
            lines = [line.rstrip() for line in f]
        title = lines[0].lstrip("# ").strip()
        keywords, suggests, body = [], {}, []
        for line in lines[1:]:
            if line.lower().startswith("keywords:"):
                keywords = [k.strip().lower() for k in line.split(":", 1)[1].split(",") if k.strip()]
            elif line.lower().startswith("suggests:"):
                suggests = parse_suggests(line.split(":", 1)[1])
            elif line.strip():
                body.append(line.strip())
        notes.append(Note(os.path.basename(path), title, keywords, suggests, " ".join(body)))
    return notes


class KnowledgeRetriever:
    """Keyword retriever over the knowledge notes."""

    def __init__(self, notes: List[Note]):
        self.notes = notes
        # Inverted index: stemmed keyword -> notes that list it.
        self.index: Dict[str, List[Note]] = {}
        for note in notes:
            for keyword in note.keywords:
                for token in tokenize(keyword):
                    self.index.setdefault(token, [])
                    if note not in self.index[token]:
                        self.index[token].append(note)

    def retrieve(self, request: str, k: int = 2) -> List[Note]:
        """Return up to k notes whose keywords appear in the request, best first."""
        counts: Dict[str, int] = {}
        for token in set(tokenize(request)):
            for note in self.index.get(token, []):
                counts[note.name] = counts.get(note.name, 0) + 1
        ranked = sorted(self.notes, key=lambda n: (-counts.get(n.name, 0), n.name))
        results = []
        for note in ranked:
            if counts.get(note.name, 0) > 0:
                results.append(Note(note.name, note.title, note.keywords, note.suggests,
                                    note.text, counts[note.name]))
        return results[:k]
