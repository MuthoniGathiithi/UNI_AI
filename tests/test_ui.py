"""The web page, run by Streamlit's own test tool."""

import pytest
from streamlit.testing.v1 import AppTest

import scripts.embeddings


@pytest.fixture
def page(monkeypatch):
    def fail():
        raise OSError("no download in tests")

    monkeypatch.setattr(scripts.embeddings, "EmbeddingGenerator", fail)
    monkeypatch.setenv("UNI_AI_MODEL_URL", "http://127.0.0.1:9/v1")
    return AppTest.from_file("../frontend/app_ui.py", default_timeout=60).run()


def click(page, label):
    next(button for button in page.button if button.label == label).click()
    return page.run()


def test_question_shows_past_papers_without_a_model(page):
    page.text_area[0].set_value("What is a binary tree?")
    click(page, "Search past papers")
    assert not page.exception
    assert any("[1] Data Structures and Algorithms" in text.value for text in page.markdown)
    assert any("No AI model is connected" in text.value for text in page.caption)


def test_empty_question_shows_a_warning(page):
    click(page, "Search past papers")
    assert any("Type a question first" in warning.value for warning in page.warning)


def test_example_button_fills_the_question(page):
    click(page, "Stack versus queue")
    assert page.text_area[0].value == "Stack versus queue"


def test_practice_test(page):
    click(page, "Make a practice test")
    assert not page.exception
    assert any(heading.value.startswith("Practice test") for heading in page.subheader)
