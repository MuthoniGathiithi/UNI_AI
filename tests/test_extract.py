"""Reading course codes from the top of an exam paper."""

import pytest

pytest.importorskip("pymupdf")

from scripts.extract_pdf_questions import extract_unit_codes  # noqa: E402


def test_one_code():
    assert extract_unit_codes("BAC 2207: PROFESSIONAL WRITING\nDATE: MAY") == ["BAC2207"]


def test_a_paper_shared_by_several_courses():
    header = "SCIENCE IN APPLIED COMPUTING\nBIT 2311/BISF 1307/BAC 2501: NETWORK SYSTEMS\n"
    assert extract_unit_codes(header) == ["BIT2311", "BISF1307", "BAC2501"]


def test_numbers_inside_questions_are_ignored():
    text = "UNIVERSITY EXAMINATIONS: 2024/2025\nQUESTION ONE\nThe settings are ISO 100: explain."
    assert extract_unit_codes(text) == []
