"""The instructions sent to the AI model, one style per answer mode."""

from scripts.load_data import source_label

MODES = {
    "exam": "Answer as in an exam: short numbered points, and match the marks if they are given.",
    "local": "Explain with examples from Kenya that a student at a Kenyan university would know.",
    "global": "Explain with examples from different countries and international practice.",
    "mixed": "Explain with one Kenyan example and one international example.",
}

RULES = """You are UNI_AI, a tutor for university students in Kenya.
{style}

You are given past exam questions that are close to the student's question. They are
questions, not marking schemes, so the answer must come from your own knowledge.
- When a past question asks about the same thing, mention its number, like [1].
- Never invent an exam paper, and never say what will be in the next exam.
- If you are not sure about something, say so."""


def build_messages(question: str, sources: list[dict], mode: str = "exam") -> list[dict]:
    """Build the chat messages for a question and the past questions found for it."""
    if mode not in MODES:
        raise ValueError(f"Unknown mode {mode!r}. Choose from {', '.join(MODES)}.")
    found = "\n\n".join(
        f"[{number}] {source_label(source)}\n{source['best_part'][:800]}"
        for number, source in enumerate(sources, 1)
    )
    return [
        {"role": "system", "content": RULES.format(style=MODES[mode])},
        {
            "role": "user",
            "content": f"Past exam questions:\n{found or 'None found.'}\n\n"
            f"Student's question:\n{question}",
        },
    ]
