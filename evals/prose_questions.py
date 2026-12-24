"""Print what a reviewer reads to count the questions an agent asked in a session.

    python evals/prose_questions.py <session file>...

The TCW plugin gives agents in Claude Code a list for the questions that wait for the
person. Agents may still ask in the text of a reply, where the list does not have it.
How often they do can only be counted by reading: a request for a decision often has no
question mark. So this marks nothing and counts nothing. For each session file it prints,
in order:

- PERSON: what the person typed, also beside a permission question or a plan, the slash
  commands and "!" commands they ran, and where they stopped the agent;
- AGENT: the agent's replies;
- LISTED and CLOSED: the calls to the list's two tools, and the whole of what each
  answered. A call that a subagent made is marked with the subagent's name;
- PLAN: a plan the agent showed for approval, and what came back, with the person's words;
- DIALOG: Claude Code's own question dialog, and the person's answer;
- REFUSED: a call to another tool that the person refused, with the words they typed;
- WENT BACK: the person went back in the conversation. What this took out of it stands
  before that line, and each piece is marked "taken out". It is known only once the person
  has sent another message.

A code block and a file or picture in a message are replaced by a note in square brackets.
Left out without a note are the agent's thinking, its calls to other tools, what those and
the person's commands printed, a subagent's replies, which go to the main agent, and
Claude Code's own messages, such as the summary after a compaction.

Claude Code keeps session files under `~/.claude/projects/`, one for each session, and
the files of a session's subagents in a folder beside it, which this reads by itself.
They hold a person's own words. Read only those that the person has agreed to, and put
no text from them into this repository.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

#: The list's two tools, by the end of the name Claude Code gives them.
LIST_TOOLS = {"__ask_questions": "LISTED", "__close_questions": "CLOSED"}
DIALOG = "AskUserQuestion"
PLAN = "ExitPlanMode"
CODE_LEFT_OUT = "[code left out]"
#: What Claude Code puts before the words a person typed with a refusal.
SAID = "the user said:\n"
#: What Claude Code writes where the person stopped the agent.
STOPPED = "[Request interrupted by user"


class Event(NamedTuple):
    at: str
    who: str
    text: str


def events_of(session: Path) -> list[Event]:
    """Everything a reviewer reads of one session, in the order it happened."""
    entries = _entries(session)
    events = list(_events_in(entries, None))
    for path in sorted((session.with_suffix("") / "subagents").glob("*.jsonl")):
        events += _events_in(_entries(path), _name_of(path))
    # Times are written alike, so their order is that of their letters.
    for start, end in _taken_out(entries):
        events = [one._replace(who=f"{one.who} (taken out)")
                  if start <= one.at < end and not one.who.endswith("(taken out)") else one
                  for one in events]
        # First, so that it stands before the message sent at that time.
        events.insert(0, Event(end, "WENT BACK", "The person went back in the conversation."))
    return sorted(events, key=lambda event: event.at)


def _taken_out(entries: list[dict]) -> Iterator[tuple[str, str]]:
    """From when to when each stretch lasted that the person went back over. Each entry
    names the one it follows. A message that follows one which something else followed
    already was sent after going back to there."""
    followed: dict[str | None, str] = {}
    for entry in entries:
        if "uuid" not in entry:
            continue
        at, before = str(entry.get("timestamp", "")), entry.get("parentUuid")
        typed = _typed(entry) if entry.get("type") == "user" else ""
        if before in followed and typed and not typed.startswith(STOPPED):
            yield followed[before], at
        followed.setdefault(before, at)


def _events_in(entries: list[dict], agent: str | None) -> Iterator[Event]:
    """The events of one file. `agent` names the subagent it belongs to, if any: of a
    subagent only the calls count, since the person does not read its replies."""
    answers = {block.get("tool_use_id"): _text_of(block.get("content"))
               for entry in entries for block in _blocks(entry)
               if block.get("type") == "tool_result"}
    names = {block.get("id"): str(block.get("name", ""))
             for entry in entries for block in _blocks(entry)
             if block.get("type") == "tool_use"}
    by = "" if agent is None else f" by {agent}"
    for entry in entries:
        at = str(entry.get("timestamp", ""))
        if agent is None and (typed := _typed(entry)):
            yield Event(at, "PERSON", typed)
        for name, words in _beside_a_call(entry, names):
            yield Event(at, f"{name}{by}", words)
        if entry.get("type") != "assistant":
            continue
        for block in _blocks(entry):
            if block.get("type") == "text" and agent is None:
                if text := without_code(block.get("text", "")).strip():
                    yield Event(at, "AGENT", text)
            elif block.get("type") == "tool_use":
                found = _call(block, answers.get(block.get("id"), "[none]"))
                if found is not None:
                    yield Event(at, f"{found[0]}{by}", found[1])


def _typed(entry: dict) -> str:
    """What the person typed in this entry; empty when it holds something else."""
    if entry.get("type") == "attachment":
        # A message typed while the agent was working.
        queued = entry.get("attachment") or {}
        is_typed = (queued.get("type") == "queued_command"
                    and (queued.get("origin") or {}).get("kind") == "human")
        return _text_of(queued.get("prompt")).strip() if is_typed else ""
    if (entry.get("type") != "user" or entry.get("isMeta")
            or entry.get("isCompactSummary")):
        return ""
    text = _text_of((entry.get("message") or {}).get("content")).strip()
    command = re.search(r"<command-name>(.*?)</command-name>", text, re.DOTALL)
    if command is not None:
        given = re.search(r"<command-args>(.*?)</command-args>", text, re.DOTALL)
        return f"{command.group(1).strip()} {given.group(1) if given else ''}".strip()
    if shell := re.fullmatch(r"<bash-input>(.*)</bash-input>", text, re.DOTALL):
        return f"! {shell.group(1).strip()}"
    if text.startswith(STOPPED):
        return text
    # Every Claude Code that has the list says where a message came from. One without
    # that is Claude Code's own, or another session's.
    return text if (entry.get("origin") or {}).get("kind") == "human" else ""


def _beside_a_call(entry: dict, names: dict) -> Iterator[tuple[str, str]]:
    """What the person did at a call's permission question. Words typed with a "no" are
    in the call's answer, and words typed with a "yes" stand beside it."""
    if entry.get("type") != "user" or (entry.get("origin") or {}).get("kind") == "human":
        return
    blocks = _blocks(entry)
    results = [block for block in blocks if block.get("type") == "tool_result"]
    for block in results:
        name = names.get(block.get("tool_use_id"), "a tool")
        # Of these, `_call` prints the whole answer.
        if entry.get("toolDenialKind") == "user-rejected" and not _kind_of(name):
            _, _, said = _text_of(block.get("content")).partition(SAID)
            yield "REFUSED", f"{name}: {entry.get('userFeedback') or said or '[no words]'}"
    said = _text_of([block for block in blocks if block.get("type") != "tool_result"])
    if results and said.strip():
        yield "PERSON", said.strip()


def _kind_of(name: str) -> str | None:
    """What a call to this tool is printed as; none for a tool that is not printed."""
    if name in (DIALOG, PLAN):
        return "DIALOG" if name == DIALOG else "PLAN"
    return next((kind for end, kind in LIST_TOOLS.items() if name.endswith(end)), None)


def _call(block: dict, answer: str) -> tuple[str, str] | None:
    kind = _kind_of(str(block.get("name", "")))
    given = block.get("input") or {}
    asked = given.get("questions")
    questions = [one for one in asked if isinstance(one, dict)] if isinstance(asked, list) else []
    lines: list[str] = []
    if kind is None:
        return None
    if kind == "DIALOG":
        for one in questions:
            lines.append(f"- {one.get('question', '')}")
            lines += [f"  [{option.get('label', '')}] {option.get('description', '')}".rstrip()
                      for option in one.get("options") or []]
    elif kind == "PLAN":
        plan = str(given.get("plan") or "").strip()
        lines.append(without_code(plan) or "[the plan is not in the session file]")
        if plan:
            answer = answer.replace(plan, "[the plan, as above]")
    elif kind == "LISTED":
        group = [f"{word} {given[key]}" for key, word in
                 (("group", "group:"), ("title", "title:"), ("asked_by", "asked by"))
                 if given.get(key)]
        lines += ["; ".join(group)] if group else []
        for one in questions:
            lines.append(f"- {one.get('text', '')}")
            lines += [f"  {word}: {one[key]}" for key, word in
                      (("assumption", "assumed"), ("item", "about"), ("background", "background"))
                      if one.get(key)]
    else:
        lines += [f"- {one.get('number', '')} as {one.get('as', '')}"
                  + (f": {one['assumption']}" if one.get("assumption") else "")
                  for one in questions]
    if not questions and asked:
        lines.append(f"- {asked}")
    return kind, "\n".join([*lines, f"answer: {answer}"])


def without_code(text: str) -> str:
    """The text with each fenced code block replaced by a note that it was there."""
    kept: list[str] = []
    fence = ""
    for line in text.splitlines():
        mark = re.match(r" {0,3}(`{3,}|~{3,})(.*)", line)
        if fence:
            if mark and mark.group(1).startswith(fence) and not mark.group(2).strip():
                fence = ""
        elif mark:
            fence = mark.group(1)
            kept.append(CODE_LEFT_OUT)
        else:
            kept.append(line)
    return "\n".join(kept)


def _entries(path: Path) -> list[dict]:
    entries = []
    # Not splitlines(), which also splits at U+2028 and others that JSON holds as they are.
    for line in path.read_text(encoding="utf-8").split("\n"):
        try:
            entry = json.loads(line)
        except ValueError:
            continue  # The last line of a session still being written.
        if isinstance(entry, dict):
            entries.append(entry)
    return entries


def _blocks(entry: dict) -> list[dict]:
    content = (entry.get("message") or {}).get("content")
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def _text_of(content) -> str:
    """The text of a message or an answer, with a note where it holds something else."""
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(b.get("text", "") if b.get("type") == "text"
                     else f"[{b.get('type', 'something')} left out]"
                     for b in content if isinstance(b, dict))


def _name_of(path: Path) -> str:
    """The subagent's name, or else what it was started with."""
    try:
        about = json.loads(path.with_suffix(".meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        about = {}
    return about.get("name") or about.get("description") or path.stem


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    parser.add_argument("sessions", nargs="+", type=Path, metavar="session file")
    for session in parser.parse_args(argv).sessions:
        if not session.is_file():
            parser.error(f"there is no file {session}")
        print(f"===== {session.name} =====\n")
        for number, event in enumerate(events_of(session), 1):
            print(f"[{number}] {event.who}\n{event.text}\n")
    return 0


if __name__ == "__main__":
    # Sessions hold characters some consoles cannot show, as on Windows.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
