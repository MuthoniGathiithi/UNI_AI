"""Load the past exam questions and look them up."""

import json
import random
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "questions.json"
REQUIRED_FIELDS = ("id", "paper", "subject", "unit_codes", "year", "number", "marks", "question")


class QuestionLoader:
    """All past questions, held in memory."""

    def __init__(self, path: Path = DATA_FILE):
        self.questions: list[dict] = json.loads(Path(path).read_text(encoding="utf-8"))
        for question in self.questions:
            missing = [field for field in REQUIRED_FIELDS if field not in question]
            if missing:
                raise ValueError(f"Question {question.get('id')} has no {', '.join(missing)}")

    def subjects(self) -> list[str]:
        return sorted({q["subject"] for q in self.questions})

    def paper_count(self) -> int:
        return len({q["paper"] for q in self.questions})

    def by_subject(self, subject: str) -> list[dict]:
        """Every question in a subject, newest paper first."""
        found = [q for q in self.questions if q["subject"].lower() == subject.strip().lower()]
        return sorted(found, key=lambda q: q["year"], reverse=True)

    def by_unit_code(self, code: str) -> list[dict]:
        """Every question from papers with this course code, such as "BBIT 106"."""
        wanted = code.replace(" ", "").upper()
        return [q for q in self.questions if wanted in q["unit_codes"]]

    def practice_test(
        self, subject: str, size: int, rng: random.Random | None = None
    ) -> list[dict]:
        """Pick random questions from one subject, never the same one twice."""
        available = self.by_subject(subject)
        return (rng or random).sample(available, min(size, len(available)))


def source_label(question: dict) -> str:
    """Name the paper a question came from: "Statistics (BUSS202), 2024 paper, Question 2"."""
    codes = f" ({'/'.join(question['unit_codes'])})" if question["unit_codes"] else ""
    label = f"{question['subject']}{codes}, {question['year']} paper"
    if question["number"]:
        label += f", Question {question['number']}"
    return label
