"""
Find the past questions closest to what a student asked.

This is the "retrieval" in retrieval-augmented generation (RAG). A past question
has several parts, (a), (b), (c), often on different topics. Each part is
compared on its own, and a question scores as high as its best part.

There are two ways to compare:
- MeaningSearch uses a sentence model, so "how do I avoid copying other
  people's work" finds questions about plagiarism.
- KeywordSearch (BM25) only matches words. The app falls back to it when the
  sentence model can't be downloaded.
"""

import logging
import math
import re
from collections import Counter

import numpy as np

logger = logging.getLogger(__name__)

PART_START = re.compile(r"\n(?=\s*(?:[a-z][).]|\([a-z]\)))")
WORD = re.compile(r"[a-z0-9#+]+")
STOP_WORDS = frozenset(
    "a an and are as at be between by can define describe discuss do does explain for from how i "
    "in is it mark marks mks of on one or question that the this three to two what when which who "
    "why with you".split()
)


def split_parts(text: str) -> list[str]:
    """Split a question into its lettered parts."""
    parts = [" ".join(part.split()) for part in PART_START.split(text)]
    return [part for part in parts if len(part) > 25] or [" ".join(text.split())]


def words(text: str) -> list[str]:
    """Lower-case words without common ones, with simple endings removed."""
    result = []
    for word in WORD.findall(text.lower()):
        if word in STOP_WORDS:
            continue
        for ending in ("ing", "ies", "es", "ed", "s"):
            if word.endswith(ending) and len(word) - len(ending) >= 3:
                word = word[: -len(ending)]
                break
        result.append(word)
    return result


class MeaningSearch:
    name = "meaning"
    # Below this, matches were unrelated in tests (see scripts/evaluate_search.py).
    minimum_score = 0.30

    def __init__(self, texts: list[str], embedder):
        self.embedder = embedder
        self.vectors = embedder.embed_texts(texts)

    def scores(self, query: str) -> np.ndarray:
        return self.vectors @ self.embedder.embed_texts([query])[0]


class KeywordSearch:
    name = "keywords"
    minimum_score = 1e-9

    def __init__(self, texts: list[str]):
        self.counts = [Counter(words(text)) for text in texts]
        self.lengths = np.array([max(sum(count.values()), 1) for count in self.counts])
        self.found_in = Counter(word for count in self.counts for word in count)

    def scores(self, query: str) -> np.ndarray:
        total = np.zeros(len(self.counts))
        relative_length = self.lengths / self.lengths.mean()
        for word in set(words(query)):
            containing = self.found_in[word]
            if not containing:
                continue
            rarity = math.log(1 + (len(self.counts) - containing + 0.5) / (containing + 0.5))
            used = np.array([count[word] for count in self.counts])
            total += rarity * used * 2.2 / (used + 1.2 * (0.25 + 0.75 * relative_length))
        return total


class RAGSystem:
    """Search over all past questions."""

    def __init__(self, questions: list[dict], embedder=None):
        self.questions = questions
        self.parts: list[str] = []
        self.owners: list[int] = []
        for index, question in enumerate(questions):
            for part in split_parts(question["question"]):
                self.parts.append(part)
                self.owners.append(index)

        texts = [
            f"{questions[owner]['subject']}: {part}"
            for owner, part in zip(self.owners, self.parts, strict=True)
        ]
        self.search = MeaningSearch(texts, embedder) if embedder else KeywordSearch(texts)

    def retrieve(self, query: str, top_k: int = 5, subject: str | None = None) -> list[dict]:
        """
        The closest questions, best first. Each is a copy of the question with
        "score" and "best_part", the part that matched.
        """
        if not query.strip():
            return []
        scores = self.search.scores(query)
        results: list[dict] = []
        used: set[int] = set()
        for position in np.argsort(-scores, kind="stable"):
            if scores[position] < self.search.minimum_score or len(results) == top_k:
                break
            owner = self.owners[position]
            question = self.questions[owner]
            if owner in used or (subject and question["subject"] != subject):
                continue
            used.add(owner)
            results.append(
                {**question, "score": float(scores[position]), "best_part": self.parts[position]}
            )
        return results


def create_rag_system(questions: list[dict]) -> RAGSystem:
    """Search by meaning if the sentence model loads, otherwise by keywords."""
    try:
        from scripts.embeddings import EmbeddingGenerator

        return RAGSystem(questions, EmbeddingGenerator())
    except Exception as error:  # no internet, package missing or a damaged download
        logger.warning("Sentence model not available, searching by keywords: %s", error)
        return RAGSystem(questions)
