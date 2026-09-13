"""The UNI_AI web page. Start it with:  streamlit run frontend/app_ui.py"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import UniAI  # noqa: E402
from scripts.load_data import source_label  # noqa: E402
from scripts.prompts import MODES  # noqa: E402

ALL_SUBJECTS = "All subjects"
MODE_LABELS = {
    "exam": "Exam style",
    "local": "Kenyan examples",
    "global": "International examples",
    "mixed": "Both kinds of examples",
}
EXAMPLES = [
    "Avoid copying others' work",
    "How does a computer start?",
    "Stack versus queue",
]

st.set_page_config(page_title="UNI_AI", page_icon="🎓", layout="centered")


@st.cache_resource(show_spinner="Reading the past papers. The first start takes about a minute.")
def load_app() -> UniAI:
    return UniAI()


@st.cache_data(ttl=60, show_spinner=False)
def model_connected() -> bool:
    return load_app().llm.is_available()


def show_question(question: dict, title: str) -> None:
    marks = f" · {question['marks']} marks" if question["marks"] else ""
    with st.expander(f"{title}{marks}"):
        # st.text shows the question exactly as printed, including code and symbols.
        st.text(question["question"])


def use_example(text: str) -> None:
    st.session_state["question"] = text


def ask_tab(app: UniAI) -> None:
    connected = model_connected()
    st.text_area(
        "Your question",
        key="question",
        placeholder="For example: What is a binary tree?",
        height=90,
    )
    for column, example in zip(st.columns(len(EXAMPLES)), EXAMPLES, strict=True):
        column.button(example, on_click=use_example, args=(example,), width="stretch")

    left, right = st.columns(2)
    subject = left.selectbox("Subject", [ALL_SUBJECTS, *app.loader.subjects()], key="ask_subject")
    mode = right.selectbox(
        "Answer style",
        list(MODES),
        format_func=MODE_LABELS.get,
        disabled=not connected,
        help=None if connected else "Connect an AI model to get written answers.",
    )

    if not st.button("Search past papers", type="primary"):
        return
    question = st.session_state["question"]
    if not question.strip():
        st.warning("Type a question first.")
        return

    with st.spinner("Writing an answer..." if connected else "Searching..."):
        result = app.ask(
            question,
            mode=mode,
            subject=None if subject == ALL_SUBJECTS else subject,
            write_answer=connected,
        )

    if result.answer:
        st.subheader("Answer")
        st.markdown(result.answer)
        st.caption("Written by an AI model, which can be wrong. Check it against your notes.")
    elif result.problem:
        st.error(f"{result.problem} The past questions below still work.")

    st.subheader("Where this came up in past papers")
    if not result.sources:
        st.info("No past question is close to this. Try other words or another subject.")
    for number, source in enumerate(result.sources, 1):
        st.markdown(f"**[{number}] {source_label(source)}**")
        st.text(source["best_part"][:400] + ("..." if len(source["best_part"]) > 400 else ""))
        show_question(source, "See the full question")
    if not connected:
        st.caption(
            "No AI model is connected, so this shows past questions without a written answer. "
            "The README explains how to connect one."
        )


def browse_tab(app: UniAI) -> None:
    subject = st.selectbox("Subject", app.loader.subjects(), key="browse_subject")
    for question in app.loader.by_subject(subject):
        show_question(question, source_label(question))


def practice_tab(app: UniAI) -> None:
    left, right = st.columns(2)
    subject = left.selectbox("Subject", app.loader.subjects(), key="practice_subject")
    size = right.number_input("How many questions", min_value=1, max_value=10, value=3)
    if st.button("Make a practice test", type="primary"):
        st.session_state["test"] = app.loader.practice_test(subject, int(size))
        st.session_state["test_size"] = int(size)

    test = st.session_state.get("test")
    if not test:
        return
    if len(test) < st.session_state["test_size"]:
        st.info(f"This subject has {len(test)} questions, so the test has all of them.")
    st.subheader(f"Practice test: {test[0]['subject']}")
    for number, question in enumerate(test, 1):
        st.markdown(f"**{number}. From: {source_label(question)}**")
        st.text(question["question"])


def main() -> None:
    app = load_app()
    st.title("🎓 UNI_AI")
    st.write(
        f"Study with {len(app.loader.questions)} real questions from "
        f"{app.loader.paper_count()} past university exam papers."
    )
    if app.rag.search.name == "keywords":
        st.warning("The sentence model did not load, so search only matches exact words for now.")
    ask, browse, practice = st.tabs(["Ask", "Browse by subject", "Practice test"])
    with ask:
        ask_tab(app)
    with browse:
        browse_tab(app)
    with practice:
        practice_tab(app)


main()
