"""`tcw work choice` (TCW-273 rule 3, criteria 1, 2, 5, 6 and the text form's
part of 7)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tcw.work.choices import CHOICE_IDS, CHOICES
from tests.projectfiles import write_manifest
from tests.work.jira.conftest import fake, jira_project, tcw  # noqa: F401 (fixtures)
from tests.work.projects import connect, git, make_project, write_item
from tests.test_choice_config import option

#: Rule 1 of the spec, written out: what each choice asks and offers.
SHIPPED = {
    "pick-items": ("Should this item be worked on in this run?", {
        "work": "Work on it", "leave": "Leave it out"}),
    "run-stages": ("How should the remaining stages be done?", {
        "here": "In this session", "subagents": "Hand stages to subagents"}),
    "settle-audit": ("What should be done about the audit's advice?", {
        "keep": "Leave it as it is", "recommend": "Do what the audit recommends",
        "discard": "Discard it", "discuss": "Talk about it first"}),
}


def app(tmp_path: Path, choices: dict | None = None, **work) -> Path:
    """A project `app` with two items, one nested in the other."""
    config = dict(work) if choices is None else {"choices": choices, **work}
    root = make_project(tmp_path, "app", config=config)
    for folder in (EPIC, PART):
        write_item(root, folder, {"title": "T", "stage": "request", "priority": "medium"})
    return root


EPIC = "2026-10-01-epic"
PART = f"{EPIC}/2026-10-02-part"


def as_json(run) -> dict:
    assert (run.code, run.err) == (0, ""), run.err
    return json.loads(run.out)


def heads(text: str) -> list[str]:
    """The first line of each option in the text form."""
    options = text.split("\nOptions:\n", 1)[1].split("\nRules for the agent:\n", 1)[0]
    return [line[2:] for line in options.splitlines() if line.startswith("- ")]


# ── criterion 1 ─────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", CHOICE_IDS)
def test_with_nothing_configured_the_question_and_tcws_options_are_printed(
        name, tmp_path, tcw):  # noqa: F811
    root = make_project(tmp_path, "app", config=None)
    question, labels = SHIPPED[name]
    run = tcw(["choice", name], root)
    assert (run.code, run.err) == (0, "")
    assert run.out.startswith(question + "\n")
    assert heads(run.out) == [f"{label} ({ident})" for ident, label in labels.items()]
    for one in CHOICES[name].options:
        assert f"  {one.description}\n" in run.out
        assert f"  Instruction: {one.instruction}\n" in run.out
    assert "\nItems" not in run.out
    shown = as_json(tcw(["choice", name, "--json"], root))
    assert list(shown) == ["schema", "choice", "question", "project", "items", "options"]
    assert (shown["schema"], shown["choice"], shown["question"], shown["project"],
            shown["items"]) == (2, name, question, "app", [])
    assert [(o["id"], o["label"]) for o in shown["options"]] == list(labels.items())
    assert all(list(o) == ["id", "label", "description", "instruction", "own"]
               and o["own"] is False for o in shown["options"])


# ── criterion 2 ─────────────────────────────────────────────────────────────────────

INHERIT = {"inherit": True}


@pytest.mark.parametrize(("entries", "expected"), [
    ([INHERIT, option("keep")], {"keep": True, "recommend": False, "discard": False,
                                 "discuss": False}),
    ([option("mine"), option("keep")], {"mine": True, "keep": True}),
    ([option("mine"), INHERIT], {"mine": True, "keep": False, "recommend": False,
                                 "discard": False, "discuss": False}),
])
def test_a_projects_options_are_shown_in_place_and_marked(tmp_path, tcw,  # noqa: F811
                                                          entries, expected):
    root = app(tmp_path, {"settle-audit": entries})
    shown = as_json(tcw(["choice", "settle-audit", "--json"], root))
    assert {o["id"]: o["own"] for o in shown["options"]} == expected
    assert [o["id"] for o in shown["options"]] == list(expected)
    label = {**SHIPPED["settle-audit"][1], "mine": "Label of mine"}
    if expected["keep"]:
        label["keep"] = "Label of keep"
    assert heads(tcw(["choice", "settle-audit"], root).out) == [
        f"{label[i]} ({i})" + (", this project's own option" if own else "")
        for i, own in expected.items()]


def test_every_line_of_an_instruction_is_indented(tmp_path, tcw):  # noqa: F811
    root = app(tmp_path, {"run-stages": [option(instruction="One.\n\n- Two.")]})
    out = tcw(["choice", "run-stages"], root).out
    assert "  Instruction: One.\n\n    - Two.\n" in out
    assert len(heads(out)) == 1


# ── criterion 5: items ──────────────────────────────────────────────────────────────


def test_an_item_is_named_in_every_form_path_takes(tmp_path, tcw):  # noqa: F811
    """With the work store in a second repository, and an item of another
    project, whose options are not the ones shown."""
    root = make_project(tmp_path, "app", config={"path": "../store/app",
                                                 "choices": {"pick-items": [option()]}})
    store = tmp_path / "store"
    (store / "app").mkdir(parents=True)
    git(store, "init", "-q")
    other = make_project(tmp_path, "lib", config={"choices": {"pick-items": []}})
    connect(root, other, "parent")
    data = {"title": "T", "stage": "request", "priority": "medium"}
    for folder in (EPIC, PART):
        made = write_item(store, folder, data)
        made.rename(store / "app" / folder)
    write_item(other, "2026-10-03-x", data)
    given = [PART, f"app.work/{EPIC}", "lib.work/2026-10-03-x"]
    shown = as_json(tcw(["choice", "pick-items", *given, "--json"], root))
    assert shown["items"] == [
        {"given": PART, "full-id": f"app.work/{PART}", "note": None},
        {"given": f"app.work/{EPIC}", "full-id": f"app.work/{EPIC}", "note": None},
        {"given": "lib.work/2026-10-03-x", "full-id": "lib.work/2026-10-03-x",
         "note": None}]
    assert (shown["project"], [o["id"] for o in shown["options"]]) == ("app", ["mine"])
    lines = tcw(["choice", "pick-items", *given], root).out.splitlines()
    assert lines[lines.index("Items, in this order:") + 1:][:3] == [
        f"1. app.work/{PART}", f"2. app.work/{EPIC}", "3. lib.work/2026-10-03-x"]


def test_ticket_keys_work_while_jira_is_unreachable(jira_project, tcw):  # noqa: F811
    first, folder = jira_project.item("One", "one")
    second, other = jira_project.item("Two", "two")
    jira_project.fake.unreachable()
    jira_project.fake.log.clear()
    shown = as_json(tcw(["choice", "settle-audit", f"{first}=Tag: add ui",
                         f"tcw.work/{second}", "--json"], jira_project.root))
    assert shown["items"] == [
        {"given": first, "full-id": f"tcw.work/{folder}", "note": "Tag: add ui"},
        {"given": f"tcw.work/{second}", "full-id": f"tcw.work/{other}", "note": None}]
    out = tcw(["choice", "settle-audit", first, f"tcw.work/{second}"],
              jira_project.root).out
    assert f"\n1. {first} (tcw.work/{folder})\n" in out
    assert f"\n2. tcw.work/{second} (tcw.work/{other})\n" in out
    assert jira_project.fake.log == []


@pytest.mark.parametrize(("note", "kept"), [
    ("Discard: done in x=y", "Discard: done in x=y"),
    ("one\ntwo\r\nthree", "one two three"),
    ("", None), (" \n ", None),
    ("x" * 200, "x" * 200),
    ("x" * 201, "x" * 200 + "… (cut at 200 characters)"),
])
def test_a_note_is_one_line(note, kept, tmp_path, tcw):  # noqa: F811
    root = app(tmp_path)
    argv = ["choice", "settle-audit", f"{EPIC}={note}"]
    [one] = as_json(tcw([*argv, "--json"], root))["items"]
    assert one["note"] == kept
    out = tcw(argv, root).out
    assert out.count("  Note: ") == (kept is not None)
    if kept:
        assert f"\n   Note: {kept}\n" in out


@pytest.mark.parametrize(("argv", "code", "says"), [
    (["pick-item"], 2, "unknown choice 'pick-item'; expected one of pick-items, "
                       "run-stages, settle-audit"),
    ([], 2, "required: choice"),
    (["pick-items", EPIC, f"app.work/{EPIC}=again"], 2, "is named twice"),
    (["pick-items", "=note"], 2, ""),
    (["pick-items", EPIC, "2026-10-09-none"], 4, "no work item"),
    (["pick-items", "app.work/2026-10-09-none"], 4, "no work item"),
    (["pick-items", EPIC, "gone.work/2026-10-09-x"], 5, "not on this machine"),
    (["pick-items", "nobody.work/2026-10-09-x"], 1, "check the spelling"),
])
def test_an_error_prints_nothing_on_standard_output(tmp_path, tcw,  # noqa: F811
                                                    argv, code, says):
    root = app(tmp_path)
    write_manifest(root, {"gone": "../gone"})
    for more in ([], ["--json"]):
        run = tcw(["choice", *argv, *more], root)
        assert (run.code, run.out) == (code, ""), run.err
        assert says in run.err
    if code in (1, 4, 5):                     # the code `tcw work path` gives it
        assert tcw(["path", argv[-1]], root).code == code


# ── criterion 6, and what is left alone ─────────────────────────────────────────────


def test_a_choice_that_is_turned_off_prints_no_text(tmp_path, tcw):  # noqa: F811
    root = app(tmp_path, {"pick-items": []})
    run = tcw(["choice", "pick-items", EPIC], root)
    assert (run.code, run.out) == (0, "")
    assert "offers no options for 'pick-items'" in run.err
    assert "own words" in run.err
    run = tcw(["choice", "pick-items", EPIC, "--json"], root)
    assert run.code == 0
    shown = json.loads(run.out)
    assert shown["options"] == [] and len(shown["items"]) == 1
    # An error is still an error.
    assert tcw(["choice", "pick-items", "2026-10-09-none"], root).code == 4


def test_nothing_is_written(tmp_path, tcw):  # noqa: F811
    root = app(tmp_path)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "x")
    assert tcw(["choice", "settle-audit", f"{EPIC}=Tag: x", PART], root).code == 0
    assert git(root, "status", "--porcelain", "--ignored") == ""


def test_a_missing_parent_does_not_stop_a_choice_without_items(tmp_path, tcw):  # noqa: F811
    """UC-6: nothing the project inherits is read for it."""
    parent = make_project(tmp_path, "top", config={"tags": ["a"]})
    root = app(tmp_path)
    connect(root, parent, "parent", inherit=["config"])
    parent.rename(tmp_path / "moved")
    (tmp_path / "moved/.tcw").rename(tmp_path / "moved/off")
    assert tcw(["tags", "list"], root).code == 7       # it is missing
    assert tcw(["choice", "run-stages"], root).code == 0


def test_the_active_projects_store_is_opened_once_for_all_the_items(
        tmp_path, tcw, monkeypatch):  # noqa: F811
    import tcw.work.cli as cli
    root, opened = app(tmp_path), []
    real = cli.open_backend
    monkeypatch.setattr(cli, "open_backend",
                        lambda *a, **k: opened.append(a) or real(*a, **k))
    assert tcw(["choice", "pick-items", EPIC, PART, "--json"], root).code == 0
    assert len(opened) == 1


# ── criterion 7: the rules for the agent ────────────────────────────────────────────


def test_the_text_ends_with_every_rule_for_the_agent(tmp_path, tcw):  # noqa: F811
    root = app(tmp_path)
    for argv in (["run-stages", EPIC], ["pick-items"]):
        out = tcw(["choice", *argv], root).out
        rules = " ".join(out.split("\nRules for the agent:\n", 1)[1].split())
        for rule in (
                "Show the person the question, the items and the options",
                "show the whole instruction of each option that is this project's own",
                "Accept an answer by label, by ID or in the person's own words",
                "A later answer for an item replaces an earlier one",
                "Do nothing about an item that got no answer",
                "Do not treat an answer as a qa verdict"):
            assert rule in rules, rule


def test_what_the_instructions_behind_the_options_keep_to():
    said = {(name, o.id): o.instruction for name, c in CHOICES.items() for o in c.options}
    assert "no word to move it out of a stage whose record the backend keeps" in \
        said["pick-items", "work"]
    assert "Moves stay in this session" in said["run-stages", "subagents"]
    assert "give the reason the audit found" in said["settle-audit", "discard"]
    assert ('Discard an item only when the answer says so, or is "Do what the audit '
            'recommends" for an item whose note begins with "Discard:".') in \
        said["settle-audit", "recommend"]


def test_tcws_own_options_keep_the_rules_a_projects_options_have():
    from tcw.work.config import parse_work_config
    for name, choice in CHOICES.items():
        entries = [{f: getattr(o, f) for f in ("id", "label", "description",
                                               "instruction")} for o in choice.options]
        config, problems = parse_work_config({"choices": {name: entries}})
        assert problems == [] and len(config.choices[name]) == len(entries)
