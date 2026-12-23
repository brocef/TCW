"""Where TCW's skills and procedure ask a choice (TCW-273 rules 4 and 5,
criterion 7). That an agent follows the wording cannot be tested here."""

import re
from pathlib import Path

import pytest

from tcw.cli import main
from tcw.work.choices import CHOICES, RULES

REPO = Path(__file__).resolve().parents[1]

#: The three places that ask, with the choice each asks.
PLACES = {
    "skills/extras-autonomous-work/SKILL.md": "pick-items",
    "skills/commands-drive-work-to-completion/SKILL.md": "run-stages",
    "tcw/work/procedures/audit-backlog.md": "settle-audit",
}

#: Rule 5 of the spec, word for word, and the rest of the rule it stands in.
AUDIT_RULE = """\
**An audit asks before changing the board**, with the `settle-audit` choice, for every item it
recommends a change to. Each item gets its own answer, picked or in words. In words, one answer may
cover one kind of change, such as "yes to the tag edits", or the discards when the question named
each of them. Asking once for everything is a blanket yes on decisions that deserve thought: when
the person says yes to everything, ask again by kind. Discard an item only when the answer says so, or
is "Do what the audit recommends" for an item whose note begins with "Discard:". Otherwise ask again,
naming it. Ask in words about a finding that belongs to no item. It names every item by its
full identifier, and a change it recommends to another project's item is
written to run in the project that owns it, starting
`tcw -C tcw://<id>.path/`."""


def flat(path: str) -> str:
    return " ".join((REPO / path).read_text(encoding="utf-8").split())


@pytest.mark.parametrize("path", PLACES)
def test_each_place_names_the_command_on_a_line_of_its_own(path):
    text = (REPO / path).read_text(encoding="utf-8")
    blocks = re.findall(r"```sh\n(.*?)```", text, flags=re.DOTALL)
    [block] = [b for b in blocks if "tcw work choice" in b]
    assert block.startswith(f"tcw work choice {PLACES[path]} ")
    assert block.count("\n") == 1, "the command shares its block with another"
    assert "'" in block and '"' not in block


@pytest.mark.parametrize("path", PLACES)
def test_each_place_says_how_to_quote_a_note_and_what_to_do_without_the_command(path):
    said = flat(path)
    assert re.search(r"in single quotes, (and leave apostrophes out|without an apostrophe)", said.replace("**", ""))
    assert "has no such command, ask in your own words" in said


@pytest.mark.parametrize("path", PLACES)
def test_no_place_states_a_default_options_label(path):
    """A copy would go on being offered after a project changed the options."""
    said = flat(path).lower()
    stated = [o.label for c in CHOICES.values() for o in c.options
              if re.search(rf"\b{re.escape(o.label.lower())}\b", said)]
    assert stated == []


def test_an_unattended_run_asks_only_which_items():
    for path in ("skills/extras-autonomous-work/SKILL.md",
                 "tcw/work/procedures/unattended-work.md"):
        assert "run-stages" not in flat(path), path


def test_the_work_skill_holds_the_audits_rule_word_for_word():
    said = flat("skills/work/SKILL.md")
    assert " ".join(AUDIT_RULE.split()) in said
    for old in ("grouped by kind", "Asking per item is unusable"):
        assert old not in said


def test_the_audit_says_how_a_note_begins():
    said = flat("tcw/work/procedures/audit-backlog.md")
    for wanted in ('"Discard:"', '"Tag:"', "a discard first", "ordered by kind of change"):
        assert wanted in said, wanted


#: What an answer allows, which a changed word could turn round. Each is a part
#: of the instruction an agent follows once the person has picked that option.
SAID = (
    ("pick-items", "work", "Work on this item in this run."),
    ("pick-items", "leave", "Do not work on this item in this run. Do not change it or move it."),
    ("run-stages", "here", "Work the remaining stages yourself, in this session, except for what a "
                           "stage's own instructions give to someone else"),
    ("run-stages", "subagents", "except those that the `work` skill says are never handed over"),
    ("run-stages", "subagents", "Moves stay in this session"),
    ("settle-audit", "keep", "Do not change this item, and do not do what the audit recommends for it."),
    ("settle-audit", "recommend", "Make the changes the audit recommends for this item, and no others."),
    ("settle-audit", "discard", "If the audit found none, ask the person for one first."),
    ("settle-audit", "discuss", "Do not change this item yet."),
)


@pytest.mark.parametrize("choice, option, said", SAID)
def test_an_options_instruction_keeps_what_it_allows(choice, option, said):
    [found] = [o for o in CHOICES[choice].options if o.id == option]
    assert said in found.instruction


def test_the_commands_reference_and_the_help_say_how_to_quote_a_note(capsys):
    assert "in single quotes, without an apostrophe" in flat("skills/work/references/commands.md")
    with pytest.raises(SystemExit):
        main(["work", "choice", "--help"])
    assert "in single quotes, without an apostrophe" in " ".join(capsys.readouterr().out.split())


def test_the_agent_is_told_to_follow_the_option_picked():
    assert "For each answer, follow the instruction of the option picked." in RULES
