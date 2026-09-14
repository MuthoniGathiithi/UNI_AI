#!/usr/bin/env python3
"""
UNI_AI: ask a question, get the past exam questions closest to it and, when an
AI model is connected, a written answer.

    python app/main.py "What is a binary tree?"
    python app/main.py "Explain subnetting" --mode local --subject "Data Communications"
    python app/main.py --subjects
"""

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.llm_client import LLMClient, ModelError  # noqa: E402
from scripts.load_data import QuestionLoader, source_label  # noqa: E402
from scripts.prompts import MODES, build_messages  # noqa: E402
from scripts.rag import RAGSystem, create_rag_system  # noqa: E402


@dataclass
class Result:
    """What the student sees: the past questions found, and an answer or the reason for none."""

    sources: list[dict] = field(default_factory=list)
    answer: str | None = None
    problem: str | None = None


class UniAI:
    def __init__(
        self,
        loader: QuestionLoader | None = None,
        rag: RAGSystem | None = None,
        llm: LLMClient | None = None,
    ):
        self.loader = loader or QuestionLoader()
        self.rag = rag or create_rag_system(self.loader.questions)
        self.llm = llm or LLMClient()

    def ask(
        self,
        question: str,
        mode: str = "exam",
        top_k: int = 3,
        subject: str | None = None,
        write_answer: bool = True,
    ) -> Result:
        """Find past questions and, unless write_answer is False, write an answer."""
        if not question.strip():
            raise ValueError("Type a question first.")
        result = Result(sources=self.rag.retrieve(question, top_k=top_k, subject=subject))
        if write_answer:
            try:
                result.answer = self.llm.chat(build_messages(question, result.sources, mode))
            except ModelError as error:
                result.problem = str(error)
        return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Study with past exam questions.")
    parser.add_argument("question", nargs="?", help="what you want to know")
    parser.add_argument("--mode", choices=MODES, default="exam", help="style of the answer")
    parser.add_argument("--subject", help="only search this subject")
    parser.add_argument("--subjects", action="store_true", help="list the subjects and stop")
    args = parser.parse_args()

    loader = QuestionLoader()
    if args.subjects:
        for subject in loader.subjects():
            print(f"{subject}: {len(loader.by_subject(subject))} questions")
        return 0
    if not args.question or not args.question.strip():
        parser.error("type a question, or use --subjects")
    if args.subject and args.subject not in loader.subjects():
        parser.error(f"no subject called {args.subject!r}, use --subjects to see them")

    result = UniAI(loader).ask(args.question, mode=args.mode, subject=args.subject)
    if result.answer:
        print(f"{result.answer}\n")
    else:
        print(f"No written answer: {result.problem}\n")
    print(
        "Closest past exam questions:" if result.sources else "No past question is close to this."
    )
    for number, source in enumerate(result.sources, 1):
        print(f"\n[{number}] {source_label(source)}\n    {source['best_part'][:300]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
