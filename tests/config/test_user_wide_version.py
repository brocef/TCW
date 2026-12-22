"""A `tcw-version` line in the user-wide file (TCW-150): still refused, and
the message says why and what to do."""

from __future__ import annotations

import pytest

from tests.config.conftest import tcw

SAID = ("tcw-version: the user-wide file takes no version, since every TCW on this "
        "machine reads it; remove this line")
SHARED = "a shared key; a personal file cannot set it"


@pytest.mark.parametrize("argv", [("work", "list"), ("validate",)])
def test_the_message_says_why_and_what_to_do(personal, argv):
    personal.user("tcw-version: 4.4.2\nuser:\n    name: Sam\n")
    ran = tcw(personal.root, *argv)
    said = ran.out + ran.err
    assert ran.code == 1 and SAID in said and SHARED not in said, ran


def test_another_shared_key_there_keeps_its_message(personal):
    personal.user({"work": {"path": "board"}})
    ran = tcw(personal.root, "validate")
    assert f"work.path: {SHARED}" in ran.out and "takes no version" not in ran.out, ran


def test_the_local_file_still_takes_the_line(personal):
    personal.local({"user": {"name": "Sam"}})
    assert "tcw-version" in personal.local_file.read_text(encoding="utf-8")
    assert tcw(personal.root, "validate").code == 0


def test_a_key_of_that_name_deeper_down_is_an_ordinary_one(personal):
    personal.user("work:\n    tcw-version: 4.4.2\n")
    ran = tcw(personal.root, "validate")
    assert f"work.tcw-version: {SHARED}" in ran.out, ran


def test_origin_gives_the_reason(personal):
    personal.user("tcw-version: 4.4.2\n")
    ran = tcw(personal.root, "project", "config", "--origin")
    said = ran.out + ran.err
    assert "takes no version" in said and "shared key" not in said, ran
