"""The question data and the scripts that build it."""

import json
import random

import pytest

from scripts.build_data import DATA_DIR, build, join_fragments, question_marks, question_number
from scripts.load_data import QuestionLoader, source_label


def test_questions_file_is_up_to_date(loader):
    raw = json.loads((DATA_DIR / "extracted_questions.json").read_text(encoding="utf-8"))
    papers = json.loads((DATA_DIR / "papers.json").read_text(encoding="utf-8"))
    assert build(raw, papers) == loader.questions


def test_every_question_has_a_subject_and_year(loader):
    for question in loader.questions:
        assert question["subject"] not in ("", "Unknown")
        assert question["year"].isdigit()


def test_words_from_questions_are_not_course_codes(loader):
    # "ISO 100", "take 800 photos" and "of 250 words" were once saved as course codes.
    codes = {code for question in loader.questions for code in question["unit_codes"]}
    assert not codes & {"ISO100", "TAKE800", "OF250", "OF150", "IF200", "TO100"}


def test_no_question_appears_twice(loader):
    texts = [" ".join(q["question"].lower().split()) for q in loader.questions]
    assert len(texts) == len(set(texts))
    ids = [q["id"] for q in loader.questions]
    assert len(ids) == len(set(ids))


def test_split_list_items_go_back_to_their_question():
    texts = ["QUESTION ONE\nPick a topic:", "5. Finding a job", "QUESTION TWO\nDefine an array."]
    assert join_fragments(texts) == [
        "QUESTION ONE\nPick a topic:\n5. Finding a job",
        "QUESTION TWO\nDefine an array.",
    ]


@pytest.mark.parametrize(
    ("text", "number", "marks"),
    [
        ("QUESTION TWO (15 MARKS)\na) Define a stack [5 marks]", 2, 15),
        ("Question One\na) Define a stack. 6 marks\nb) Define a queue. 4 marks", 1, 10),
        ("Q3. Write an article. (10 Marks)", 3, 10),
        ("Write an article.", None, None),
    ],
)
def test_number_and_marks_are_read_from_the_question(text, number, marks):
    assert question_number(text) == number
    assert question_marks(text) == marks


def test_a_paper_without_details_stops_the_build():
    with pytest.raises(SystemExit, match="newpaper"):
        build([{"source_file": "contentitemfile_newpaper.pdf", "question": "Q1. Why?"}], {})


def test_find_by_subject_and_course_code(loader):
    assert loader.by_subject("statistics") == loader.by_subject("Statistics") != []
    assert {q["subject"] for q in loader.by_unit_code("bbit 106")} == {
        "Data Structures and Algorithms"
    }
    assert loader.by_unit_code("NOPE999") == []


def test_practice_test_has_no_repeats_and_stops_at_what_exists(loader):
    test = loader.practice_test("Statistics", 5, random.Random(1))
    assert len({q["id"] for q in test}) == 5
    assert {q["subject"] for q in test} == {"Statistics"}
    assert len(loader.practice_test("Cyber Security", 10)) == len(
        loader.by_subject("Cyber Security")
    )


def test_source_label_names_the_paper():
    question = {"subject": "Statistics", "unit_codes": ["BUSS202"], "year": "2024", "number": 2}
    assert source_label(question) == "Statistics (BUSS202), 2024 paper, Question 2"
    question.update(unit_codes=[], number=None)
    assert source_label(question) == "Statistics, 2024 paper"


def test_incomplete_data_is_reported(tmp_path):
    path = tmp_path / "questions.json"
    path.write_text('[{"id": "x"}]')
    with pytest.raises(ValueError, match="paper, subject"):
        QuestionLoader(path)
