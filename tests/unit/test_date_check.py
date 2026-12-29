"""Check that invented dates are found, however they are written."""

import pytest

from commerceiq.generation.date_check import invented_dates

EVIDENCE = (
    '{"initiated_on": "2026-12-22"} Valid from 1 March 2026. Today is 2026-12-30.'
)


@pytest.mark.parametrize(
    "answer",
    [
        "It started on 2026-12-22.",
        "It started on 2026\u201112\u201122.",  # the special hyphens of the model
        "It started on 22 December 2026.",
        "It started on Dec 22nd.",
        "The rule is from March 1, 2026.",
        "It takes 7\u201314 business days. You may 2 times ask.",
    ],
)
def test_dates_from_the_evidence_are_fine(answer):
    assert invented_dates(answer, EVIDENCE) == []


@pytest.mark.parametrize(
    ("answer", "invented"),
    [
        ("Between 2026-12-30 and 2027-01-12.", ["2027-01-12"]),
        ("By 12 January 2027.", ["12 January 2027"]),
        ("By January 12th.", ["January 12th"]),
        ("It started on 22 December 2025.", ["22 December 2025"]),
    ],
)
def test_invented_dates_are_found(answer, invented):
    assert invented_dates(answer, EVIDENCE) == invented
