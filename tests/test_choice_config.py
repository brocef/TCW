"""`work.choices`: what a project may write under it, and which options it then
offers (TCW-273 rules 1 and 2, criteria 2 to 4)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from tcw.cli import main
from tcw.config import load_config
from tcw.work.choices import CHOICE_IDS, CHOICES
from tcw.work.config import parse_work_config
from tests.projectfiles import config_file, write_config_file
from tests.work.projects import connect, make_project

BUILTIN = {"builtin": True}


def option(ident: str = "mine", **changes) -> dict:
    return {"id": ident, "label": f"Label of {ident}", "description": f"About {ident}.",
            "instruction": f"Do {ident}.", **changes}


def without(field: str) -> dict:
    return {k: v for k, v in option().items() if k != field}


def offered(entries, choice: str = "settle-audit"):
    config, problems = parse_work_config({"choices": {choice: entries}})
    assert problems == [], [str(p) for p in problems]
    return config.choices[choice]


@pytest.fixture
def validate(monkeypatch, capsys, tmp_path):
    """`tcw validate` with personal configuration on, which the suite turns
    off, and no user-wide file but one the test names: its exit code and all
    it printed."""
    def run(root: Path, **env: str) -> tuple[int, str]:
        for name, value in {"TCW_NO_PERSONAL_CONFIG": "",
                            "XDG_CONFIG_HOME": str(tmp_path / "nobody"), **env}.items():
            monkeypatch.setenv(name, value)
        monkeypatch.chdir(root)
        code = main(["validate"])
        said = capsys.readouterr()
        return code, said.out + said.err
    return run


# ── which options a list gives ─────────────────────────────────────────────────────


def test_with_nothing_configured_each_choice_offers_tcws_own_options():
    config, problems = parse_work_config({})
    assert problems == []
    assert tuple(config.choices) == CHOICE_IDS == ("pick-items", "run-stages",
                                                   "settle-audit")
    for name, options in config.choices.items():
        assert options == CHOICES[name].options
        assert not any(o.own for o in options)


def test_an_option_with_the_id_of_one_of_tcws_replaces_it_where_it_stood():
    options = offered([BUILTIN, option("keep")])
    assert [o.id for o in options] == ["keep", "recommend", "discard", "discuss"]
    assert [o.own for o in options] == [True, False, False, False]
    assert options[0].label == "Label of keep"
    assert options[1:] == CHOICES["settle-audit"].options[1:]


def test_the_place_of_the_marker_is_the_place_of_tcws_options():
    ids = [o.id for o in offered([option("first"), BUILTIN, option("last")])]
    assert ids == ["first", "keep", "recommend", "discard", "discuss", "last"]
    ids = [o.id for o in offered([option("discard"), option("first"), BUILTIN])]
    assert ids == ["first", "keep", "recommend", "discard", "discuss"]


def test_a_list_without_the_marker_replaces_tcws_options():
    options = offered([option("mine"), option("keep")])
    assert [(o.id, o.own) for o in options] == [("mine", True), ("keep", True)]


def test_an_empty_list_offers_nothing():
    assert offered([]) == ()


def test_the_space_around_a_text_is_not_part_of_it():
    """A folded YAML text ends with a line end, which is not a second line."""
    [one] = offered([option(description="Write it.\n", label="  Only plan it ")])
    assert (one.description, one.label) == ("Write it.", "Only plan it")


def test_a_text_may_be_as_long_as_its_limit():
    [one] = offered([option(label="x" * 40, description="x" * 200,
                            instruction="y\n" * 1000 + " ")])
    assert (len(one.label), len(one.description)) == (40, 200)
    assert len(offered([option(instruction="x" * 2000)])[0].instruction) == 2000


# ── what is refused ─────────────────────────────────────────────────────────────────

#: Each mistake in one list: the list, and words of its one message.
MISTAKES = {
    "not a list": ({"id": "x"}, "expected a list of options"),
    "nothing": (None, "expected a list of options"),
    "not an option": (["keep"], "an option must be a mapping"),
    **{f"no {field}": ([without(field)], f"has no '{field}'")
       for field in ("id", "label", "description", "instruction")},
    **{f"blank {field}": ([option(**{field: "  "})], f"'{field}' must be text")
       for field in ("id", "label", "description", "instruction")},
    **{f"{field} is a number": ([option(**{field: 7})], f"'{field}' must be text")
       for field in ("id", "label", "description", "instruction")},
    "an id against the naming rule": ([option("Plan_only")], "'id' 'Plan_only' must be"),
    "a long label": ([option(label="x" * 41)], "'label' is 41 characters long; at most 40"),
    "a long description": ([option(description="x" * 201)],
                           "'description' is 201 characters long; at most 200"),
    "a long instruction": ([option(instruction="x" * 2001)],
                           "'instruction' is 2001 characters long; at most 2000"),
    "a label of two lines": ([option(label="one\ntwo")], "'label' must be one line"),
    "a description of two lines": ([option(description="one\ntwo")],
                                   "'description' must be one line"),
    "an extra key": ([option(icon="star")], "unknown key(s) icon"),
    "an id used twice": ([option("a"), option("a", label="Other")],
                         "the id 'a' is used twice"),
    **{f"a {key}": ([option(**{key: "tcw work list"})],
                    f"'{key}' is not allowed: an option is text")
       for key in ("command", "file", "generate", "skill", "blob", "when")},
}


@pytest.mark.parametrize("case", MISTAKES)
def test_each_mistake_is_one_problem_that_names_the_key(case, tmp_path, validate):
    """Read from a real file, below an `inherit: true` where there is a list,
    so the entry's number is its place in the file. `tcw validate` exits 1."""
    value, says = MISTAKES[case]
    in_list = isinstance(value, list)
    if in_list:
        value = [{"inherit": True}, *value]
    root = make_project(tmp_path, "app", config={"choices": {"run-stages": value}})
    [problem] = [str(p) for p in load_config(root).problems]
    place = f"work.choices.run-stages[{len(value) - 1}]" if in_list \
        else "work.choices.run-stages"
    assert place in problem and says in problem, problem
    code, said = validate(root)
    assert code == 1, said
    assert place in said


@pytest.mark.parametrize(("entries", "place", "says"), [
    ([{"inherit": True}, option(), {"inherit": True}], "[2]",
     "a list may hold one 'inherit' entry"),
    ([{"builtin": True}], "[0]", "'builtin' is not written in a file"),
    ([{"inherit": False}], "[0]", "'inherit' takes only the value true"),
    ([{"inherit": True, "id": "x"}], "[0]", "an 'inherit' entry stands alone"),
])
def test_what_is_refused_of_the_entry_that_keeps_tcws_options(entries, place, says, tmp_path, validate):
    root = make_project(tmp_path, "app", config={"choices": {"pick-items": entries}})
    [problem] = [str(p) for p in load_config(root).problems]
    assert f"work.choices.pick-items{place}" in problem and says in problem
    code, said = validate(root)
    assert code == 1
    assert f"work.choices.pick-items{place}" in said


def test_an_unknown_choice_is_refused_naming_the_three(tmp_path, validate):
    root = make_project(tmp_path, "app", config={"choices": {"pick-item": [option()]}})
    code, said = validate(root)
    assert code == 1
    assert "work.choices.pick-item: unknown choice" in said
    assert all(name in said for name in CHOICE_IDS)


@pytest.mark.parametrize("value", ["none", ["pick-items"]])
def test_the_key_itself_takes_a_mapping(value):
    config, [problem] = parse_work_config({"choices": value})
    assert str(problem).startswith("work.choices: expected a mapping")
    assert config.choices["run-stages"] == CHOICES["run-stages"].options


def test_an_instruction_may_name_a_command_in_words(tmp_path, validate):
    root = make_project(tmp_path, "app", config={"choices": {"settle-audit": [
        option(instruction="Then run `tcw work discard`.")]}})
    code, said = validate(root)
    assert code == 0, said


# ── who may set it ──────────────────────────────────────────────────────────────────


MINE = {"work": {"choices": {"pick-items": [option()]}}}


def test_a_personal_file_may_not_set_it(tmp_path, validate):
    root = make_project(tmp_path, "app", config={})
    (root / ".tcw/tcw-config.local.yaml").write_text(
        "tcw-version: 4.0.0\n" + yaml.safe_dump(MINE), encoding="utf-8")
    code, said = validate(root)
    assert code == 1
    assert "work.choices.pick-items: a shared key; a personal file cannot set it" in said


def test_the_user_wide_file_may_not_set_it(tmp_path, validate):
    root = make_project(tmp_path, "app", config={})
    wide = tmp_path / "home" / "tcw" / "config.yaml"
    wide.parent.mkdir(parents=True)
    wide.write_text(yaml.safe_dump(MINE), encoding="utf-8")
    code, said = validate(root, XDG_CONFIG_HOME=str(tmp_path / "home"))
    assert code == 1
    assert "work.choices.pick-items: a shared key; a personal file cannot set it" in said


@pytest.mark.parametrize(("name", "key", "value"), [
    ("TCW_WORK_CHOICES__APP", "work.choices", "{pick-items: []}"),
    ("TCW_WORK_CHOICES_PICK_ITEMS__APP", "work.choices.pick-items", "[]"),
])
def test_a_variable_may_not_set_it(tmp_path, name, key, value, validate):
    root = make_project(tmp_path, "app", config={})
    code, said = validate(root, **{name: value})
    assert code == 1
    assert f"{name}: {key} is a shared key; an environment variable cannot set it" in said


def test_a_child_does_not_get_its_parents_options(tmp_path):
    parent = make_project(tmp_path, "top", config={"tags": ["seen"], "choices": {
        "pick-items": [option()]}})
    child = make_project(tmp_path, "part", config={})
    connect(child, parent, "parent", inherit=["config"])
    connect(parent, child, "children")
    config = load_config(child)
    assert config.problems == []
    assert "seen" in config.work.tags                # the link does pass `config`
    assert config.work.choices["pick-items"] == CHOICES["pick-items"].options
    assert [o.id for o in load_config(parent).work.choices["pick-items"]] == ["mine"]


# ── tcw project config ───────────────────────────────────────────────────────────────


def test_project_config_prints_each_choice_with_one_entry_for_tcws_own(tmp_path):
    root = make_project(tmp_path, "app", config={"choices": {
        "run-stages": [], "settle-audit": [option(), {"inherit": True}]}})
    done = subprocess.run(["tcw", "project", "config"], cwd=root, capture_output=True,
                          text=True, encoding="utf-8", check=True)
    assert yaml.safe_load(done.stdout)["work"]["choices"] == {
        "pick-items": [BUILTIN], "run-stages": [],
        "settle-audit": [option(), BUILTIN]}
    assert done.stdout.count("- builtin: true  # tcw/work/choices.py\n") == 2


def test_a_null_under_work_keeps_tcws_options(tmp_path):
    root = make_project(tmp_path, "app", config={})
    path = config_file(root)
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    document["work"] = {"choices": None}
    write_config_file(path, yaml.safe_dump(document))
    config = load_config(root)
    assert config.problems == []
    assert config.work.choices["pick-items"] == CHOICES["pick-items"].options
