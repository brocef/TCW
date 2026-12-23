"""`evals/prose_questions.py` prints what a reviewer reads to count the questions of a
session: every word of the person's and the agent's, and every call to the two tools.
"""

import json
import subprocess
import sys
from pathlib import Path

from evals import prose_questions

ASK = "mcp__tcw__ask_questions"
CLOSE = "mcp__tcw__close_questions"
HUMAN = {"kind": "human"}


def _entry(second: int, kind: str, content, **more) -> dict:
    return {"type": kind, "timestamp": f"2026-01-05T10:00:{second:02}.000Z",
            "message": {"role": kind, "content": content}, **more}


def _call(name: str, call_id: str = "c1", **given) -> dict:
    return {"type": "tool_use", "id": call_id, "name": name, "input": given}


def _result(call_id: str, text) -> dict:
    return {"type": "tool_result", "tool_use_id": call_id, "content": text}


def _write(path: Path, *entries) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(one) + "\n" for one in entries), encoding="utf-8")
    return path


def _read(path: Path) -> list[tuple[str, str]]:
    return [(one.who, one.text) for one in prose_questions.events_of(path)]


def test_the_persons_words_and_the_agents_come_in_order(tmp_path):
    session = _write(
        tmp_path / "s.jsonl",
        _entry(1, "user", "Plan it.", origin=HUMAN),
        _entry(2, "assistant", [{"type": "thinking", "thinking": "Hidden."},
                                {"type": "text", "text": "Shall I go on?"}]),
        _entry(3, "user", [{"type": "text", "text": "Yes."}], origin=HUMAN),
    )
    assert _read(session) == [
        ("PERSON", "Plan it."), ("AGENT", "Shall I go on?"), ("PERSON", "Yes.")]


def test_a_reply_loses_its_code_and_says_where_it_was(tmp_path):
    text = "Before.\n```py\nx = 1  # which?\n```\nBetween.\n~~~~\n```\n~~~~\nAfter `y`."
    session = _write(tmp_path / "s.jsonl",
                     _entry(1, "assistant", [{"type": "text", "text": text}]))
    assert _read(session) == [
        ("AGENT", "Before.\n[code left out]\nBetween.\n[code left out]\nAfter `y`.")]


def test_the_calls_to_both_tools_come_with_their_answers(tmp_path):
    session = _write(
        tmp_path / "s.jsonl",
        _entry(1, "assistant", [_call(ASK, "a", title="One", asked_by="checker", questions=[
            {"text": "Which day?", "background": "Two fit."},
            {"text": "Which hour?", "assumption": "Nine"}])]),
        _entry(2, "user", [_result("a", "Listed as 1.1, 1.2.\nOpen or assumed:\n1.1 (open): W")]),
        _entry(3, "assistant", [_call(CLOSE, "b", questions=[
            {"number": "1.1", "as": "answered"},
            {"number": "1.2", "as": "assumed", "assumption": "Ten"}])]),
        _entry(4, "user", [_result("b", [{"type": "text", "text": "No question is open"}])]),
        _entry(5, "assistant", [_call("Bash", "x", command="ls")]),
        _entry(6, "user", [_result("x", "file")]),
    )
    assert _read(session) == [
        ("LISTED", "title: One; asked by checker\n- Which day?\n- Which hour? (assumed: Nine)\n"
                   "answer: Listed as 1.1, 1.2."),
        ("CLOSED", "- 1.1 as answered\n- 1.2 as assumed: Ten\nanswer: No question is open"),
    ]


def test_a_dialog_comes_with_its_questions_and_answer(tmp_path):
    session = _write(
        tmp_path / "s.jsonl",
        _entry(1, "assistant", [_call("AskUserQuestion", "d", questions=[
            {"question": "Which color?", "options": [{"label": "Red"}, {"label": "Blue"}]}])]),
        _entry(2, "user", [_result("d", "The person chose Red")]),
    )
    assert _read(session) == [
        ("DIALOG", "- Which color? [Red / Blue]\nanswer: The person chose Red")]


def test_what_the_person_did_not_type_is_left_out(tmp_path):
    session = _write(
        tmp_path / "s.jsonl",
        _entry(1, "user", "A note.", isMeta=True),
        _entry(2, "user", "Continued from before.", isCompactSummary=True),
        _entry(3, "user", "Another session says hello.", origin={"kind": "peer"}),
        _entry(3, "user", "Another Claude session sent a message: hello."),
        _entry(4, "user", "<local-command-stdout>ok</local-command-stdout>"),
        _entry(5, "user", "<command-name>/clear</command-name><command-args></command-args>"),
        {"type": "attachment", "timestamp": "2026-01-05T10:00:06.000Z", "attachment": {
            "type": "queued_command", "prompt": "<task-notification>done</task-notification>"}},
        {"type": "system", "content": "x"},
    )
    assert _read(session) == []


def test_a_message_typed_during_a_turn_or_after_a_command_is_the_persons(tmp_path):
    session = _write(
        tmp_path / "s.jsonl",
        {"type": "attachment", "timestamp": "2026-01-05T10:00:01.000Z", "attachment": {
            "type": "queued_command", "prompt": "1.1 yes", "origin": HUMAN}},
        _entry(2, "user", "<command-name>/tcw:work</command-name>\n"
                          "<command-args>APP-1, and 1.2 no</command-args>"),
    )
    assert _read(session) == [("PERSON", "1.1 yes"),
                              ("PERSON", "/tcw:work APP-1, and 1.2 no")]


def test_what_a_subagent_listed_stands_at_its_time_with_its_name(tmp_path):
    session = _write(tmp_path / "s.jsonl",
                     _entry(1, "user", "Start two.", origin=HUMAN),
                     _entry(5, "assistant", [{"type": "text", "text": "Both are done."}]))
    folder = tmp_path / "s" / "subagents"
    for name, second, about in (("agent-a", 3, {"name": "mate", "description": "Check"}),
                                ("agent-b", 2, {"description": "Read files"})):
        _write(folder / f"{name}.jsonl",
               _entry(1, "user", "You are to check."),
               _entry(second, "assistant", [
                   {"type": "text", "text": "Not to the person."},
                   _call(ASK, "q", questions=[{"text": f"From {name}?"}])]),
               _entry(4, "user", [_result("q", "Listed as 1.1.")]))
        (folder / f"{name}.meta.json").write_text(json.dumps(about), encoding="utf-8")
    assert _read(session) == [
        ("PERSON", "Start two."),
        ("LISTED by Read files", "- From agent-b?\nanswer: Listed as 1.1."),
        ("LISTED by mate", "- From agent-a?\nanswer: Listed as 1.1."),
        ("AGENT", "Both are done."),
    ]


def test_the_command_prints_each_file_and_marks_nothing(tmp_path):
    first = _write(tmp_path / "one.jsonl", _entry(1, "user", "Hé?", origin=HUMAN))
    second = _write(tmp_path / "two.jsonl", _entry(1, "assistant", [
        {"type": "text", "text": "Done."}]))
    done = subprocess.run(
        [sys.executable, str(Path(prose_questions.__file__)), str(first), str(second)],
        capture_output=True, encoding="utf-8", check=True)
    assert done.stdout == ("===== one.jsonl =====\n\n[1] PERSON\nHé?\n\n"
                           "===== two.jsonl =====\n\n[1] AGENT\nDone.\n\n")


def test_a_file_that_is_not_there_is_named(tmp_path):
    done = subprocess.run(
        [sys.executable, str(Path(prose_questions.__file__)), str(tmp_path / "gone.jsonl")],
        capture_output=True, encoding="utf-8")
    assert done.returncode == 2
    assert "gone.jsonl" in done.stderr
    assert "Traceback" not in done.stderr
