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


def test_a_character_that_only_python_takes_for_a_line_break_loses_nothing(tmp_path):
    # Claude Code writes U+2028, U+2029 and U+0085 as they are.
    text = "One\u2028two\u2029three\u0085four?"
    session = tmp_path / "s.jsonl"
    session.write_text(json.dumps(_entry(1, "user", text, origin=HUMAN), ensure_ascii=False)
                       + "\n", encoding="utf-8")
    assert _read(session) == [("PERSON", text)]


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
            {"text": "Which day?", "background": "Two fit.", "item": "APP-1"},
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
        ("LISTED", "title: One; asked by checker\n"
                   "- Which day?\n  about: APP-1\n  background: Two fit.\n"
                   "- Which hour?\n  assumed: Nine\n"
                   "answer: Listed as 1.1, 1.2.\nOpen or assumed:\n1.1 (open): W"),
        ("CLOSED", "- 1.1 as answered\n- 1.2 as assumed: Ten\nanswer: No question is open"),
    ]


def test_a_dialog_comes_with_its_questions_and_answer(tmp_path):
    session = _write(
        tmp_path / "s.jsonl",
        _entry(1, "assistant", [_call("AskUserQuestion", "d", questions=[
            {"question": "Which color?", "options": [
                {"label": "Red", "description": "Costs more"}, {"label": "Blue"}]}])]),
        _entry(2, "user", [_result("d", "The person chose Red")]),
    )
    assert _read(session) == [
        ("DIALOG", "- Which color?\n  [Red] Costs more\n  [Blue]\n"
                   "answer: The person chose Red")]


def test_a_refused_closing_stands_with_every_reason(tmp_path):
    said = "1.1 is still open: say what you assume.\n1.2 is still open: say what you assume."
    session = _write(
        tmp_path / "s.jsonl",
        _entry(1, "assistant", [_call(CLOSE, "a", questions=[{"number": "1.1", "as": "assumed"},
                                                             {"number": "1.2", "as": "assumed"}])]),
        _entry(2, "user", [_result("a", said)]))
    assert _read(session) == [
        ("CLOSED", f"- 1.1 as assumed\n- 1.2 as assumed\nanswer: {said}")]


def test_a_call_that_got_no_answer_says_so(tmp_path):
    session = _write(tmp_path / "s.jsonl", _entry(1, "assistant", [
        _call(ASK, "a", questions="Which day?")]))
    assert _read(session) == [("LISTED", "- Which day?\nanswer: [none]")]


def test_a_plan_comes_with_what_the_person_typed_to_it(tmp_path):
    plan = "# Plan\nI chose Postgres; tell me if that is wrong.\n```\ncode\n```"
    session = _write(
        tmp_path / "s.jsonl",
        _entry(1, "assistant", [_call("ExitPlanMode", "a", plan=plan)]),
        _entry(2, "user", [_result("a", "Rejected. The user said:\nNo, use SQLite")],
               toolDenialKind="user-rejected", userFeedback="No, use SQLite"),
        _entry(3, "assistant", [_call("ExitPlanMode", "b", plan=plan)]),
        _entry(4, "user", [_result("b", f"Approved.\n\n{plan}"),
                           {"type": "text", "text": "Yes, but keep the names"}]),
        _entry(5, "assistant", [_call("ExitPlanMode", "c")]))
    shown = "# Plan\nI chose Postgres; tell me if that is wrong.\n[code left out]"
    assert _read(session) == [
        ("PLAN", f"{shown}\nanswer: Rejected. The user said:\nNo, use SQLite"),
        ("PLAN", f"{shown}\nanswer: Approved.\n\n[the plan, as above]"),
        ("PERSON", "Yes, but keep the names"),
        ("PLAN", "[the plan is not in the session file]\nanswer: [none]"),
    ]


def test_words_typed_at_a_permission_question_are_the_persons(tmp_path):
    session = _write(
        tmp_path / "s.jsonl",
        _entry(1, "assistant", [_call("Bash", name, command="ls") for name in "abcd"]),
        _entry(2, "user", [_result("a", "No. The user said:\n1.1 yes")],
               toolDenialKind="user-rejected", userFeedback="1.1 yes"),
        _entry(3, "user", [_result("b", "No. To tell you how, the user said:\n1.2 no")],
               toolDenialKind="user-rejected"),
        _entry(4, "user", [_result("c", "No.")], toolDenialKind="user-rejected"),
        _entry(5, "user", [_result("d", "file"), {"type": "text", "text": "Only this once"}]),
        _entry(6, "user", [{"type": "text", "text": "[Request interrupted by user]"}]))
    assert _read(session) == [
        ("REFUSED", "Bash: 1.1 yes"), ("REFUSED", "Bash: 1.2 no"),
        ("REFUSED", "Bash: [no words]"), ("PERSON", "Only this once"),
        ("PERSON", "[Request interrupted by user]")]


def test_what_the_person_went_back_over_is_marked(tmp_path):
    def linked(second, kind, content, uuid, parent, **more):
        return _entry(second, kind, content, uuid=uuid, parentUuid=parent, **more)

    def said(text):
        return [{"type": "text", "text": text}]

    session = _write(
        tmp_path / "s.jsonl",
        linked(1, "user", "One", "u1", None, origin=HUMAN),
        # Two calls at once: both answers follow the first call, and nobody went back.
        linked(2, "assistant", [_call("Bash", "x")], "a1", "u1"),
        linked(2, "assistant", [_call("Bash", "y")], "a2", "a1"),
        linked(3, "user", [_result("x", "1")], "r1", "a1"),
        linked(3, "user", [_result("y", "2")], "r2", "a2"),
        linked(4, "assistant", said("Shall I?"), "a3", "r2"),
        linked(5, "user", "Two", "u2", "a3", origin=HUMAN),
        linked(6, "assistant", said("Gone."), "a4", "u2"),
        linked(8, "user", "Three", "u3", "a3", origin=HUMAN),
        linked(9, "assistant", said("Kept."), "a5", "u3"))
    _write(tmp_path / "s" / "subagents" / "agent-a.jsonl",
           _entry(7, "assistant", [_call(ASK, "q", questions=[{"text": "Late?"}])]))
    assert _read(session) == [
        ("PERSON", "One"), ("AGENT", "Shall I?"),
        ("PERSON (taken out)", "Two"), ("AGENT (taken out)", "Gone."),
        ("LISTED by agent-a (taken out)", "- Late?\nanswer: [none]"),
        ("WENT BACK", "The person went back in the conversation."),
        ("PERSON", "Three"), ("AGENT", "Kept.")]


def test_going_back_to_the_first_message_takes_out_all_before(tmp_path):
    session = _write(
        tmp_path / "s.jsonl",
        {"type": "mode"},
        _entry(1, "user", "One", uuid="u1", parentUuid=None, origin=HUMAN),
        _entry(2, "user", "Other", uuid="u2", parentUuid=None, origin=HUMAN))
    assert [who for who, _ in _read(session)] == ["PERSON (taken out)", "WENT BACK", "PERSON"]


def test_what_the_person_did_not_type_is_left_out(tmp_path):
    session = _write(
        tmp_path / "s.jsonl",
        _entry(1, "user", "A note.", isMeta=True),
        _entry(2, "user", "Continued from before.", isCompactSummary=True),
        _entry(3, "user", "Another session says hello.", origin={"kind": "peer"}),
        _entry(3, "user", "Another Claude session sent a message: hello."),
        _entry(4, "user", "<local-command-stdout>ok</local-command-stdout>"),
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
        _entry(3, "user", "<command-name>/clear</command-name><command-args></command-args>"),
        _entry(4, "user", "<bash-input>git log</bash-input>"),
        _entry(5, "user", [{"type": "image", "source": {}}], origin=HUMAN),
    )
    assert _read(session) == [("PERSON", "1.1 yes"),
                              ("PERSON", "/tcw:work APP-1, and 1.2 no"),
                              ("PERSON", "/clear"), ("PERSON", "! git log"),
                              ("PERSON", "[image left out]")]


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
