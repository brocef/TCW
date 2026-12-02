"""YAML front matter at the top of a record's description.md (TCW-183 Design
2.2, 2.3, 2.5): the text between the delimiters is found with its offsets,
and writing then reading gives back the same text byte for byte."""

import pytest

from tcw import front_matter as fm


def test_reads_the_yaml_and_the_body_with_their_offsets():
    text = "---\ntcw-version: 4.3.0\nname: A\n---\n\nThe body.\n"
    found = fm.parse(text)
    assert found is not None
    assert found.yaml_text == "tcw-version: 4.3.0\nname: A\n"
    assert text[found.yaml_start:found.yaml_end] == found.yaml_text
    assert found.body == "The body.\n"
    assert text[found.body_start:] == found.body
    assert found.bom is False


@pytest.mark.parametrize("body", [
    "",
    "One line, no final newline",
    "\nA leading blank line\n",
    "Windows\r\nline\r\nendings\r\n",
    "\r\nleading Windows blank line, no final newline",
    "---\nA line of dashes inside the body is the body's\n",
    "\n\n\n",
])
def test_writing_then_reading_gives_back_the_same_body(body):
    yaml_text = "tcw-version: 4.3.0\nname: A\n"
    text = fm.compose(yaml_text, body)
    found = fm.parse(text)
    assert found is not None
    assert found.yaml_text == yaml_text
    assert found.body == body
    assert fm.compose(found.yaml_text, found.body) == text


def test_compose_lays_out_the_file_as_the_spec_says():
    assert fm.compose("a: 1\n", "Body\n") == "---\na: 1\n---\n\nBody\n"
    assert fm.compose("a: 1\n", "") == "---\na: 1\n---\n"


def test_compose_adds_a_final_newline_to_the_yaml_so_the_closing_line_stands_alone():
    text = fm.compose("a: 1", "Body")
    assert text == "---\na: 1\n---\n\nBody"
    assert fm.parse(text).yaml_text == "a: 1\n"


def test_a_byte_order_mark_is_ignored_and_reported_and_kept_when_asked():
    text = "﻿---\na: 1\n---\n\nBody\n"
    found = fm.parse(text)
    assert found is not None and found.bom is True
    assert found.yaml_text == "a: 1\n"
    assert text[found.yaml_start:found.yaml_end] == "a: 1\n"
    assert found.body == "Body\n"
    assert fm.compose(found.yaml_text, found.body, bom=found.bom) == text


def test_a_file_saved_with_windows_line_endings_throughout_reads():
    text = "---\r\na: 1\r\nb: two\r\n---\r\n\r\nBody\r\nmore\r\n"
    found = fm.parse(text)
    assert found is not None
    assert found.yaml_text == "a: 1\r\nb: two\r\n"
    assert text[found.yaml_start:found.yaml_end] == found.yaml_text
    assert found.body == "Body\r\nmore\r\n"


def test_front_matter_closed_at_the_end_of_the_file_has_an_empty_body():
    found = fm.parse("---\na: 1\n---")
    assert found is not None
    assert found.yaml_text == "a: 1\n"
    assert found.body == ""


def test_empty_front_matter_is_still_front_matter():
    found = fm.parse("---\n---\n\nBody")
    assert found is not None
    assert found.yaml_text == ""
    assert found.body == "Body"


@pytest.mark.parametrize("text", [
    "",
    "Just a description.\n",
    "---",                                  # opened, never closed
    "---\na: 1\n",                          # unclosed
    "---\na: 1\n--- \n",                    # the closing line must be exactly ---
    " ---\na: 1\n---\n",                    # so must the opening one
    "\n---\na: 1\n---\n",                   # and it must be the first line
    "----\na: 1\n----\n",
])
def test_no_front_matter(text):
    assert fm.parse(text) is None


def test_the_first_closing_line_ends_the_front_matter():
    found = fm.parse("---\na: 1\n---\nb: 2\n---\n")
    assert found.yaml_text == "a: 1\n"
    assert found.body == "b: 2\n---\n"


@pytest.mark.parametrize("text,expected", [
    ("---\ntcw-version: 4.3.0\nname: A\n---\n", True),
    ("﻿---\r\ntcw-version: 4.3.0\r\n---\r\n", True),
    ("---\nname: A\n---\n", False),              # no tcw-version
    ("---\n- tcw-version\n---\n", False),        # not a mapping
    ("---\ntcw-version: [\n---\n", False),       # does not parse
    ("tcw-version: 4.3.0\n", False),             # no front matter
    ("", False),
])
def test_is_record_text(text, expected):
    assert fm.is_record_text(text) is expected


@pytest.mark.parametrize("yaml_text,expected", [
    ("a: 1\n", False),
    ("a: 1\n---\nb: 2\n", True),
    ("a: 1\n...\n", True),
    ("a: 1\r\n---\r\n", True),
    ("a: |\n  ---- not a marker\n", False),
    ("a: '--- inside a value'\n", False),
])
def test_has_document_marker(yaml_text, expected):
    assert fm.has_document_marker(yaml_text) is expected


def test_line_of_counts_the_opening_delimiter_as_line_one():
    found = fm.parse("---\na: 1\nb: [\n---\n")
    # The YAML's own line 2 (b: [) is the file's line 3.
    assert found.file_line(2) == 3
