"""The choices TCW has an agent ask a person, and the options each one offers
(TCW-273).

A **choice** is a question with **options** to pick from. The questions and
their IDs are TCW's. A project changes the options under `work.choices`, which
`tcw.work.config` reads, and `tcw work choice` prints them. An option is text:
the agent reads its instruction, and TCW runs nothing.

This module imports nothing from the configuration, which imports it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Option:
    """One answer a person can give. `own` is true for the project's own, and
    false for one of TCW's."""

    id: str
    label: str
    description: str
    instruction: str
    own: bool = False


@dataclass(frozen=True)
class Choice:
    id: str
    question: str
    options: tuple[Option, ...]


#: The keys of an option in a configuration file, with the most characters each
#: takes. An `id` has no limit of its own.
OPTION_LIMITS = {"id": None, "label": 40, "description": 200, "instruction": 2000}

#: The fields that must be one line.
ONE_LINE = ("label", "description")

CHOICES = {choice.id: choice for choice in (
    Choice("pick-items", "Should this item be worked on in this run?", (
        Option("work", "Work on it",
               "This run works on the item.",
               "Work on this item in this run. Take the items in the order they were "
               "shown, unless the person gave another. Picking an item is no word to "
               "move it out of a stage whose record the backend keeps: the person has "
               "to tell you that separately."),
        Option("leave", "Leave it out",
               "This run does nothing about the item.",
               "Do not work on this item in this run. Do not change it or move it."),
    )),
    Choice("run-stages", "How should the remaining stages be done?", (
        Option("here", "In this session",
               "This session works the remaining stages itself. Someone else may "
               "still review the change.",
               "Work the remaining stages yourself, in this session, except for what "
               "a stage's own instructions give to someone else, such as a separate "
               "reviewer."),
        Option("subagents", "Hand stages to subagents",
               "Subagents do the work of the stages that may be handed over. This "
               "session reads their reports and moves the item.",
               "Hand the remaining stages to subagents, except those that the `work` "
               "skill says are never handed over. Each subagent loads its stage's "
               "instructions itself. Moves stay in this session: run `tcw work "
               "advance` and `tcw work discard` here, never in a subagent."),
    )),
    Choice("settle-audit", "What should be done about the audit's advice?", (
        Option("keep", "Leave it as it is",
               "Nothing about the item is changed.",
               "Do not change this item, and do not do what the audit recommends "
               "for it."),
        Option("recommend", "Do what the audit recommends",
               "The changes named in the item's note are made.",
               "Make the changes the audit recommends for this item, and no others. "
               "Discard an item only when the answer says so, or is \"Do what the "
               "audit recommends\" for an item whose note begins with \"Discard:\". "
               "Otherwise ask again, naming it."),
        Option("discard", "Discard it",
               "The item ends without its work being done, and the reason is recorded "
               "on it.",
               "Discard this item, in the project that owns it, with `tcw work "
               "discard`, and give the reason the audit found. If the audit found "
               "none, ask the person for one first."),
        Option("discuss", "Talk about it first",
               "Nothing is changed yet. The agent explains what it found, and asks "
               "again.",
               "Do not change this item yet. Tell the person what the audit found and "
               "why it recommends what it does, answer their questions, and then ask "
               "about this item again."),
    )),
)}

CHOICE_IDS = tuple(CHOICES)


def combined(choice: Choice, entries: Iterable[Option | None]) -> tuple[Option, ...]:
    """The options `choice` offers, from a project's list in which None stands
    for TCW's own. An option with the ID of one of TCW's replaces that one
    where it stood, so it does not appear a second time at its own place."""
    entries = list(entries)
    own = {option.id: option for option in entries if option is not None}
    replacing = {option.id for option in choice.options} if None in entries else set()
    offered: list[Option] = []
    for entry in entries:
        if entry is None:
            offered += [own.get(option.id, option) for option in choice.options]
        elif entry.id not in replacing:
            offered.append(entry)
    return tuple(offered)


# -- printing a choice -------------------------------------------------------------------

#: The most characters of a note that are kept.
NOTE_LIMIT = 200


@dataclass(frozen=True)
class Asked:
    """An item a choice is asked about: its name as given, its full
    identifier, and the note about it, or None."""

    given: str
    full_id: str
    note: str | None = None


def note_of(text: str) -> str | None:
    """A note as it is shown: one line, None when it says nothing, and cut,
    saying so, when it is longer than `NOTE_LIMIT`."""
    line = " ".join(text.splitlines()).strip()
    if len(line) > NOTE_LIMIT:
        return f"{line[:NOTE_LIMIT]}\u2026 (cut at {NOTE_LIMIT} characters)"
    return line or None


RULES = """\
- Show the person the question, the items and the options: each item with its
  note, and each option with its label and description. Also show the whole
  instruction of each option that is this project's own.
- Accept an answer by label, by ID or in the person's own words. One reply may
  answer for several items.
- A later answer for an item replaces an earlier one.
- Do nothing about an item that got no answer.
- For each answer, follow the instruction of the option picked.
- Do not treat an answer as a qa verdict."""


def as_text(choice: Choice, options: Iterable[Option], items: list[Asked]) -> str:
    """What `tcw work choice` prints for an agent, or a person, to read."""
    lines = [choice.question, ""]
    if items:
        lines += ["Ask this for each item. Each gets its own answer.", "",
                  "Items, in this order:"]
        for number, item in enumerate(items, 1):
            # A ticket key says something its full identifier may not; an
            # id-path is the end of it.
            shown = item.full_id if item.full_id.endswith(f"/{item.given}") or \
                item.full_id == item.given else f"{item.given} ({item.full_id})"
            lines.append(f"{number}. {shown}")
            if item.note is not None:
                lines.append(f"   Note: {item.note}")
        lines.append("")
    lines.append("Options:")
    for option in options:
        own = ", this project's own option" if option.own else ""
        lines += ["", f"- {option.label} ({option.id}){own}", f"  {option.description}"]
        first, *rest = option.instruction.splitlines()
        lines += [f"  Instruction: {first}",
                  *(f"    {line}" if line.strip() else "" for line in rest)]
    return "\n".join([*lines, "", "Rules for the agent:", "", RULES])


def as_json(choice: Choice, options: Iterable[Option], items: list[Asked],
            project: str) -> dict:
    """The same for a program. `options` is empty for a choice turned off."""
    return {
        "choice": choice.id, "question": choice.question, "project": project,
        "items": [{"given": item.given, "full-id": item.full_id, "note": item.note}
                  for item in items],
        "options": [{"id": o.id, "label": o.label, "description": o.description,
                     "instruction": o.instruction, "own": o.own} for o in options]}
