#!/usr/bin/env python3
"""
Measure how often search finds a question from the right subject.

The student questions below use everyday words on purpose, not exam wording.

Run from the project root:  python scripts/evaluate_search.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.embeddings import EmbeddingGenerator  # noqa: E402
from scripts.load_data import QuestionLoader  # noqa: E402
from scripts.rag import RAGSystem  # noqa: E402

WRITING = ("Professional Writing", "Information Literacy")
CASES = [
    ("difference between stack and queue", ("Data Structures and Algorithms",)),
    ("how do I avoid copying other people's work", WRITING),
    ("what happens when a computer starts up", ("Computer Hardware and Maintenance",)),
    ("how are hackers punished by law", ("Cybercrime and the Law",)),
    ("camera settings for blurry moving subjects", ("Digital Photography and Multimedia",)),
    ("splitting an IP address into subnets", ("Network Systems Design and Management",)),
    ("4 Ps of marketing", ("Marketing",)),
    ("choosing customers to sell to", ("Marketing",)),
    ("probability of picking coloured balls", ("Statistics",)),
    ("average and spread of data", ("Statistics",)),
    ("how to collect evidence from a phone", ("Computer Forensics",)),
    ("android activity lifecycle", ("Mobile App Development",)),
    ("inheritance and polymorphism in c#", ("C# Programming",)),
    ("star schema", ("Data Warehousing and Mining",)),
    ("finding patterns in large datasets", ("Data Warehousing and Mining",)),
    ("agile vs waterfall", ("Software Engineering",)),
    ("gathering requirements from users", ("Software Engineering",)),
    ("socket programming in C", ("Network Programming",)),
    ("explain packet switching", ("Data Communications",)),
    ("signal loss in decibels", ("Data Communications",)),
    ("knowledge engineer role", ("Expert Systems",)),
    ("computer that makes decisions like a human expert", ("Expert Systems",)),
    ("symmetric encryption", ("Cyber Security",)),
    ("copyright and patents", ("IT Ethics and Professional Issues",)),
    ("collision between characters in games", ("Game Design",)),
    ("vb.net message box", ("Visual Basic Programming",)),
    ("internet of things future", ("Wireless Networks",)),
    ("APA citation format", WRITING),
    ("sorting algorithm time complexity", ("Data Structures and Algorithms",)),
    ("RAM and ROM", ("Computer Hardware and Maintenance",)),
]
UNRELATED = ["how to cook ugali", "premier league results", "best beaches in Mombasa"]


def main() -> None:
    questions = QuestionLoader().questions
    systems = [RAGSystem(questions), RAGSystem(questions, EmbeddingGenerator())]
    print(f"{len(CASES)} student questions\n")
    for system in systems:
        found = [[r["subject"] for r in system.retrieve(text, top_k=3)] for text, _ in CASES]
        pairs = list(zip(found, CASES, strict=True))
        first = sum(subjects[:1] != [] and subjects[0] in right for subjects, (_, right) in pairs)
        top_three = sum(any(s in right for s in subjects) for subjects, (_, right) in pairs)
        print(f"Search by {system.search.name}")
        print(f"  right subject first:        {first} of {len(CASES)}")
        print(f"  right subject in the top 3: {top_three} of {len(CASES)}")
        for subjects, (text, _) in pairs:
            if not subjects or subjects[0] not in dict(CASES)[text]:
                print(f"    missed: {text} -> {subjects[0] if subjects else 'nothing'}")
        nothing = sum(not system.retrieve(text) for text in UNRELATED)
        print(f"  unrelated questions that correctly found nothing: {nothing} of {len(UNRELATED)}")


if __name__ == "__main__":
    main()
