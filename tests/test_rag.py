"""Finding past questions."""

import numpy as np
import pytest

import scripts.embeddings
from scripts.rag import RAGSystem, create_rag_system, split_parts


def question(id_, subject, text):
    return {"id": id_, "subject": subject, "question": text}


QUESTIONS = [
    question(
        "1",
        "Computing",
        "QUESTION ONE (20 MARKS)\na) Explain how a binary tree is traversed"
        "\nb) Describe the uses of a hash table",
    ),
    question("2", "Marketing", "QUESTION TWO\na) Explain the four Ps of the marketing mix"),
    question("3", "Biology", "QUESTION ONE\na) Describe the bark of a tree in a dry climate"),
]


class FakeEmbedder:
    """Counts a few words, so tests need no download."""

    vocabulary = ("binary", "hash", "marketing", "tree")

    def embed_texts(self, texts):
        rows = np.array([[t.lower().count(w) for w in self.vocabulary] for t in texts], dtype=float)
        return rows / np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1)


@pytest.fixture(params=[None, FakeEmbedder()], ids=["keywords", "meaning"])
def rag(request):
    return RAGSystem(QUESTIONS, request.param)


def test_best_match_comes_first_with_the_part_that_matched(rag):
    results = rag.retrieve("binary tree")
    assert results[0]["id"] == "1"
    assert results[0]["best_part"].startswith("a) Explain how a binary tree")


def test_each_question_is_returned_once(rag):
    ids = [r["id"] for r in rag.retrieve("binary tree hash table")]
    assert len(ids) == len(set(ids))


def test_subject_and_number_of_results_are_respected(rag):
    assert [r["id"] for r in rag.retrieve("tree", subject="Biology")] == ["3"]
    assert len(rag.retrieve("tree", top_k=1)) == 1


def test_nothing_is_returned_when_nothing_matches(rag):
    assert rag.retrieve("ugali recipe") == []
    assert rag.retrieve("   ") == []


def test_searching_does_not_change_the_questions(rag):
    rag.retrieve("tree")
    assert "score" not in QUESTIONS[0]


def test_split_parts_keeps_a_question_without_letters_whole():
    assert split_parts("Write an article\nabout sugar.") == ["Write an article about sugar."]


def test_keywords_are_used_when_the_sentence_model_fails(monkeypatch):
    def fail():
        raise OSError("no internet")

    monkeypatch.setattr(scripts.embeddings, "EmbeddingGenerator", fail)
    assert create_rag_system(QUESTIONS).search.name == "keywords"


def test_keyword_search_on_the_real_questions(loader):
    results = RAGSystem(loader.questions).retrieve("difference between a stack and a queue")
    assert results[0]["subject"] == "Data Structures and Algorithms"
