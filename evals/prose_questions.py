"""Print what a reviewer reads to count the questions an agent asked in a session.

    python evals/prose_questions.py <session file>...

The TCW plugin gives agents in Claude Code a list for the questions that wait for the
person. Agents may still ask in the text of a reply, where the list does not have it.
How often they do can only be counted by reading: a request for a decision often has no
question mark. So this marks nothing and counts nothing. For each session file it prints,
in order:

- PERSON: what the person typed;
- AGENT: the agent's replies, without their code blocks;
- LISTED and CLOSED: the calls to the list's two tools, and what each answered. A call
  that a subagent made is marked with the subagent's name;
- DIALOG: Claude Code's own question dialog, and the person's answer.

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
CODE_LEFT_OUT = "[code left out]"


class Event(NamedTuple):
    at: str
    who: str
    text: str


def events_of(session: Path) -> list[Event]:
    """Everything a reviewer reads of one session, in the order it happened."""
    events = list(_events_in(_entries(session), None))
    for path in sorted((session.with_suffix("") / "subagents").glob("*.jsonl")):
        events += _events_in(_entries(path), _name_of(path))
    # Times are written alike, so their order is that of their letters.
    return sorted(events, key=lambda event: event.at)


def _events_in(entries: list[dict], agent: str | None) -> Iterator[Event]:
    """The events of one file. `agent` names the subagent it belongs to, if any: of a
    subagent only the calls count, since the person does not read its replies."""
    answers = {block.get("tool_use_id"): _text_of(block.get("content"))
               for entry in entries for block in _blocks(entry)
               if block.get("type") == "tool_result"}
    for entry in entries:
        at = str(entry.get("timestamp", ""))
        if agent is None and (typed := _typed(entry)):
            yield Event(at, "PERSON", typed)
        if entry.get("type") != "assistant":
            continue
        for block in _blocks(entry):
            if block.get("type") == "text" and agent is None:
                if text := without_code(block.get("text", "")).strip():
                    yield Event(at, "AGENT", text)
            elif block.get("type") == "tool_use":
                found = _call(block, answers.get(block.get("id"), ""))
                if found is not None:
                    who, text = found
                    yield Event(at, who if agent is None else f"{who} by {agent}", text)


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
        words = given.group(1).strip() if given else ""
        return f"{command.group(1).strip()} {words}" if words else ""
    # Every Claude Code that has the list says where a message came from. One without
    # that is Claude Code's own, or another session's.
    return text if (entry.get("origin") or {}).get("kind") == "human" else ""


def _call(block: dict, answer: str) -> tuple[str, str] | None:
    name = str(block.get("name", ""))
    given = block.get("input") or {}
    asked = given.get("questions")
    questions = [one for one in asked if isinstance(one, dict)] if isinstance(asked, list) else []
    kind = next((kind for end, kind in LIST_TOOLS.items() if name.endswith(end)), None)
    if name == DIALOG:
        kind = "DIALOG"
        lines = [f"- {one.get('question', '')} "
                 f"[{' / '.join(str(o.get('label', '')) for o in one.get('options') or [])}]"
                 for one in questions]
    elif kind == "LISTED":
        group = [f"{word} {given[key]}" for key, word in
                 (("group", "group:"), ("title", "title:"), ("asked_by", "asked by"))
                 if given.get(key)]
        lines = ["; ".join(group)] if group else []
        lines += [f"- {one.get('text', '')}"
                  + (f" (assumed: {one['assumption']})" if one.get("assumption") else "")
                  for one in questions]
    elif kind == "CLOSED":
        lines = [f"- {one.get('number', '')} as {one.get('as', '')}"
                 + (f": {one['assumption']}" if one.get("assumption") else "")
                 for one in questions]
    else:
        return None
    # The list's tools repeat every open question after the first line.
    said = answer if kind == "DIALOG" else answer.partition("\n")[0]
    return kind, "\n".join([*lines, f"answer: {said}"])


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
    for line in path.read_text(encoding="utf-8").splitlines():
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
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(b.get("text", "") for b in content
                     if isinstance(b, dict) and b.get("type") == "text")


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
