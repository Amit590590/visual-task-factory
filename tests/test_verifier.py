import pytest

from vtf.core import AnswerSpec
from vtf.verifier import extract_answer, verify

CH = AnswerSpec("choice", "Apple", choices=["Apple", "Kiwi", "Mango"])


@pytest.mark.parametrize("text", [
    "ANSWER: Apple", "answer: apple", "The tallest is the Apple bar.\nANSWER: **Apple**", "ANSWER: \"Apple\".",
    "I think Kiwi looks close but\nANSWER: Apple", "Answer： APPLE",
])
def test_choice_correct(text):
    assert verify(CH, text).correct


def test_choice_wrong_and_out_of_choices():
    assert verify(CH, "ANSWER: Kiwi").failure_mode == "wrong_choice"
    assert verify(CH, "ANSWER: Banana").failure_mode == "out_of_choices"
    assert verify(CH, "").failure_mode == "parse_error"


def test_last_answer_line_wins():
    assert verify(CH, "ANSWER: Kiwi\nwait, let me re-check\nANSWER: Apple").correct


def test_similar_colour_names():
    spec = AnswerSpec("choice", "light blue", choices=["blue", "light blue", "red"])
    assert verify(spec, "ANSWER: Light Blue").correct
    assert not verify(spec, "ANSWER: blue").correct
    spec2 = AnswerSpec("choice", "blue", choices=["blue", "light blue", "red"])
    assert verify(spec2, "ANSWER: blue").correct


@pytest.mark.parametrize("text,ok", [("ANSWER: yes", True), ("ANSWER: Yes, it is.", True), ("ANSWER: True", True),
                                     ("ANSWER: no", False)])
def test_yes_no(text, ok):
    assert verify(AnswerSpec("choice", "yes", choices=["yes", "no"]), text).correct is ok


@pytest.mark.parametrize("text,ok,mode", [
    ("ANSWER: 7", True, "ok"), ("ANSWER: seven", True, "ok"), ("ANSWER: 7 circles", True, "ok"),
    ("ANSWER: 8", False, "off_by_one"), ("ANSWER: 15", False, "wrong_value"), ("no idea", False, "parse_error"),
])
def test_int(text, ok, mode):
    v = verify(AnswerSpec("int", 7), text)
    assert v.correct is ok and v.failure_mode == mode


@pytest.mark.parametrize("text,ok", [("ANSWER: 42", True), ("ANSWER: 45.9", True), ("ANSWER: ~38%", True),
                                     ("ANSWER: 1,040", False), ("ANSWER: 46.5", False)])
def test_float_tolerance(text, ok):
    assert verify(AnswerSpec("float", 42, tolerance=4.0), text).correct is ok


def test_thousands_separator():
    assert verify(AnswerSpec("int", 1040), "ANSWER: 1,040").correct


@pytest.mark.parametrize("text,ok", [("ANSWER: 4:45", True), ("ANSWER: 16:45", True), ("ANSWER: 4.45", True),
                                     ("ANSWER: 4:46", True), ("ANSWER: 4:48", False), ("ANSWER: 9:20", False)])
def test_time(text, ok):
    assert verify(AnswerSpec("time", "4:45", tolerance=1), text).correct is ok


def test_time_wraps_at_12():
    assert verify(AnswerSpec("time", "12:59", tolerance=2), "ANSWER: 1:00").correct
    assert verify(AnswerSpec("time", "12:05", tolerance=0), "ANSWER: 0:05").correct


def test_hands_swapped_detected():
    v = verify(AnswerSpec("time", "3:40", tolerance=1), "ANSWER: 8:15")
    assert not v.correct and v.failure_mode == "hands_swapped"


def test_extract_answer_fallback_last_line():
    assert extract_answer("blah\n\n  12  \n") == "12"
