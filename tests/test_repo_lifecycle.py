"""This repository's own 3.0 configuration (TCW-76 Design 6 and 7; criteria
16 and 21).

TCW-70 deleted the 2.x file of this name together with the parser it
guarded. This one checks `tcw-config.yaml` against the 3.0 parser: it loads
with no problems, its `work.jira` block parses, every file a stage binds
exists and is not empty, every script a hook runs exists, each spec
template is bound once, to the spec stage's prompt, both templates carry the
sections the spec stage asks for (read from its prompt), and the
documentation entries are those of Design 6.4.
"""

from __future__ import annotations

import re
import shlex
from pathlib import Path
from types import SimpleNamespace

import pytest

from tcw.config import load_config
from tcw.work.advance import binding_applies
from tcw.work.resolve import procedure_prompt, stage_prompt
from tcw.work.config import When
from tcw.work.jira.config import parse_jira_config

REPO = Path(__file__).resolve().parent.parent
TEMPLATES = (".tcw/prompts/lifecycle/templates/spec.md",
             ".tcw/prompts/lifecycle/templates/spec-bug.md")



def _spec_headings() -> tuple[str, ...]:
    """The sections the built-in spec prompt asks for, read from its
    "**Produce**" list (`tcw/work/prompts/spec.md`), so a change to the
    prompt reaches this test."""
    prompt = " ".join((REPO / "tcw/work/prompts/spec.md").read_text(encoding="utf-8").split())
    found = re.search(r"with \w+ sections: (.*?)\.", prompt)
    assert found, "tcw/work/prompts/spec.md no longer lists the spec's sections"
    names = tuple(re.findall(r"\*\*([^*]+)\*\*", found.group(1)))
    assert names, f"no section names in {found.group(0)!r}"
    return names

# Design 6.4: `Tracker-Change` became `Jira-Change`; the upcoming entries are
# named by the item's folder name.
DOCUMENTATION = {
    ("README.md", "Public-API"),
    ("CONTRIBUTING.md", "Contributor-Workflow-Change"),
    ("docs/development/documentation.md", "Documentation-Layout-Change"),
    ("docs/guide/jira.md", "Jira-Change"),
    ("docs/guide/<topic>.md", "Guide-Topic-Change"),
    ("docs/release-notes/upcoming/<folder>.md", "Public-API"),
    ("docs/changelogs/upcoming/<folder>.md", "Any-Code-Change"),
    ("skills/<component>/SKILL.md", "Skill-Driven-Component"),
    ("skills/configure/references/<document>.md", "Configuration-Key-Change"),
    ("docs/development/use-cases.md", "Project-Setup-Change"),
    ("examples/<setup>/README.md", "Public-API"),
}

# Programs a `command:` hook runs a script with; the script is then its
# first argument. Any other program (`tcw`) is found on PATH.
INTERPRETERS = ("sh", "bash", "python", "python3")


@pytest.fixture(scope="module")
def config():
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("TCW_NO_PERSONAL_CONFIG", "1")
        return load_config(REPO)


def _bindings(config, kind):
    for name, stage in config.work.stages.items():
        for role in ("prompt", "pre", "post"):
            for binding in getattr(stage, role) or ():
                if binding.kind == kind:
                    yield name, role, binding.value
    for name, bindings in config.work.procedures.items():
        for binding in bindings:
            if binding.kind == kind:
                yield name, "procedure", binding.value


def test_the_configuration_loads_with_no_problems(config):
    assert not config.unreadable
    assert config.problems == []
    assert config.work.backend == "jira"


def test_the_jira_block_parses_with_no_problems(config):
    jira, problems = parse_jira_config(config.work.jira)
    assert problems == []
    assert jira is not None and jira.project == "TCW"


def test_every_bound_file_exists_and_is_not_empty(config):
    files = list(_bindings(config, "file"))
    assert files, "no stage binds a file"
    for stage, role, value in files:
        path = REPO / value
        assert path.is_file(), f"{stage}.{role} binds {value}, which does not exist"
        assert path.read_text(encoding="utf-8").strip(), (
            f"{stage}.{role} binds {value}, which is empty")


def test_every_hook_script_exists(config):
    commands = list(_bindings(config, "command"))
    scripts = []
    for stage, role, value in commands:
        words = shlex.split(value)
        if words[0] in INTERPRETERS:
            scripts.append(words[1])
            assert (REPO / words[1]).is_file(), (
                f"{stage}.{role} runs {value!r}, but {words[1]} does not exist")
    assert ".tcw/hooks/require_artifact.py" in scripts
    assert ".tcw/hooks/commit-item-after-move.sh" in scripts


@pytest.mark.parametrize("stage, needs", [
    ("plan", ["spec"]), ("implement", ["spec", "plan"]), ("review", ["implement"])])
def test_a_move_is_refused_until_the_stage_before_is_written(config, stage, needs):
    """The check each move runs (TCW-187 for `review`)."""
    assert [b.value for b in config.work.stages[stage].pre] == [
        f"python .tcw/hooks/require_artifact.py {name}" for name in needs]


def _bound_where(config, value):
    """Every place `value` is bound, as `(stage or procedure, role, when)`."""
    found = []
    for name, stage in config.work.stages.items():
        for role in ("prompt", "pre", "post"):
            found += [(name, role, b.when) for b in getattr(stage, role) or ()
                      if b.value == value]
    for name, bindings in config.work.procedures.items():
        found += [(name, "procedure", b.when) for b in bindings if b.value == value]
    return found


def test_each_spec_outline_is_bound_once_to_the_spec_prompt(config):
    """Each outline is bound in exactly one place, the `spec` stage's prompt,
    with the condition that picks it: the bug outline for an item tagged
    `bug`, the other for every other item. An outline bound to another stage,
    a second time, or with no condition (so both print) fails (TCW-96)."""
    spec, bug = TEMPLATES
    assert _bound_where(config, spec) == [
        ("spec", "prompt", When(tags=(), not_tags=("bug",)))]
    assert _bound_where(config, bug) == [
        ("spec", "prompt", When(tags=("bug",), not_tags=()))]


@pytest.mark.parametrize("template", TEMPLATES)
def test_a_template_carries_every_spec_section(template):
    headings = {line[3:].strip() for line in
                (REPO / template).read_text(encoding="utf-8").splitlines()
                if line.startswith("## ")}
    missing = [h for h in _spec_headings() if h not in headings]
    assert not missing, f"{template} lacks {missing}"


def test_the_documentation_entries_are_those_of_design_6_4(config):
    entries = config.work.documentation
    assert {(e.path, e.trigger) for e in entries} == DOCUMENTATION
    assert not [e for e in entries if e.trigger == "Tracker-Change"]
    assert not [e for e in entries if "<slug>" in e.path]
    assert not [e for e in entries if "dod.yaml" in e.description]
    guide = next(e for e in entries if e.trigger == "Guide-Topic-Change")
    assert "Jira-Change" in guide.description


def test_the_documentation_entries_send_editors_to_the_ownership_rules(config):
    """TCW-201 Design 4: the entries say to link to a fact's owner rather than
    restate it, and name where the ownership rules are."""
    said = {e.trigger: " ".join(e.description.split()) for e in config.work.documentation}
    clauses = {
        "Skill-Driven-Component": ("when what an agent must do with the component changes",
                                   "rather than restating it"),
        "Guide-Topic-Change": ("for a key's exact rules, its default and the behavior it controls",),
        "Jira-Change": ("for a key's exact rules, its default and the behavior it controls",),
        "Configuration-Key-Change": ("for a concept rather than restating it",),
        "Documentation-Layout-Change": ("owns each kind of documentation fact",),
    }
    rules = ("docs/development/documentation.md", "brought into line when it is edited")
    missing = []
    for trigger, phrases in clauses.items():
        if trigger != "Documentation-Layout-Change":
            phrases += rules
        missing += [f"{trigger}: {p!r}" for p in phrases if p not in said[trigger]]
    assert not missing, "entries missing a clause:\n  " + "\n  ".join(missing)
    # The old wording asked for command options to be copied into skills.
    assert "its CLI surface" not in said["Skill-Driven-Component"]


# ── TCW-195 criterion 4: each stage's composed text carries each bound file ───

# One sentence per file this repository binds, copied from that file and
# written beside its path. `test_every_sentence_occurs_once_in_its_file` checks
# each is in its file exactly once, and `test_the_sentence_table_names_every_bound_file`
# that the table names exactly the files the configuration binds, so a new
# binding cannot be left out of it.
SENTENCES = {
    ".tcw/prompts/lifecycle/abstraction.md":
        "Who owns this fact: the backend, or the repository?",
    ".tcw/prompts/lifecycle/harness.md":
        "A requirement carried only by a Claude-only mechanism is a "
        "requirement a Codex or Pi user does not get.",
    ".tcw/prompts/lifecycle/implementation.md": "## Tests that cannot narrow a criterion",
    ".tcw/prompts/lifecycle/review.md": "# Review rules for this repository",
    ".tcw/prompts/lifecycle/templates/spec.md": "A blank cell is the finding.",
    ".tcw/prompts/lifecycle/templates/spec-bug.md":
        "_The steps that produce the defect, and what happens instead of what should._",
    ".tcw/prompts/procedures/create-work.md":
        "## This project: say why the work is worth doing",
}

SPEC = ".tcw/prompts/lifecycle/templates/spec.md"
SPEC_BUG = ".tcw/prompts/lifecycle/templates/spec-bug.md"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _stand_in(tags=()):
    """What `binding_applies` reads of an item: its `tags`; and its `slug`,
    which the prompt environment names."""
    return SimpleNamespace(tags=list(tags), slug="tcw.work/TCW-0-stand-in")


def _composed(config, stage=None, procedure=None, tags=()) -> str:
    if procedure is not None:
        return _flat(procedure_prompt(config.work, procedure, item=_stand_in(tags),
                                      project_root=REPO).text)
    return _flat(stage_prompt(config.work, stage, item=_stand_in(tags),
                              project_root=REPO).text)


# Where each file is bound, written out rather than read from the configuration,
# so that a binding cannot be dropped together with its sentence (TCW-203).
_PROMPTS = ".tcw/prompts/lifecycle/"
BOUND = {
    ("spec", "prompt", _PROMPTS + "abstraction.md"),
    ("spec", "prompt", _PROMPTS + "harness.md"),
    ("spec", "prompt", _PROMPTS + "templates/spec-bug.md"),
    ("spec", "prompt", _PROMPTS + "templates/spec.md"),
    ("plan", "prompt", _PROMPTS + "abstraction.md"),
    ("implement", "prompt", _PROMPTS + "implementation.md"),
    ("implement", "prompt", _PROMPTS + "harness.md"),
    ("review", "prompt", _PROMPTS + "review.md"),
    ("create-work", "procedure", ".tcw/prompts/procedures/create-work.md"),
}


_REQUIRE = "python .tcw/hooks/require_artifact.py "
RUN = {
    ("plan", "pre", _REQUIRE + "spec"),
    ("implement", "pre", _REQUIRE + "spec"),
    ("implement", "pre", _REQUIRE + "plan"),
    ("review", "pre", _REQUIRE + "implement"),
    ("completed", "pre", "tcw validate"),
    *((stage, "post", "sh .tcw/hooks/commit-item-after-move.sh")
      for stage in ("request", "spec", "plan", "implement", "review", "qa", "completed",
                    "discarded")),
}


def test_everything_is_bound_where_it_is_meant_to_be(config):
    assert set(_bindings(config, "file")) == BOUND
    assert set(_bindings(config, "command")) == RUN


def test_the_sentence_table_names_every_bound_file(config):
    assert set(SENTENCES) == {value for _, _, value in _bindings(config, "file")}


@pytest.mark.parametrize("rel", sorted(SENTENCES))
def test_every_sentence_occurs_once_in_its_file(rel):
    text = _flat((REPO / rel).read_text(encoding="utf-8"))
    assert text.count(_flat(SENTENCES[rel])) == 1, (
        f"{rel} does not hold its sentence exactly once: {SENTENCES[rel]!r}")


@pytest.mark.parametrize("stage, tags", [
    ("spec", ()), ("spec", ("bug",)), ("plan", ()), ("implement", ()),
    ("review", ())])
def test_each_stage_carries_the_text_of_every_file_it_binds(config, stage, tags):
    text = _composed(config, stage=stage, tags=tags)
    item = _stand_in(tags)
    bound = [b.value for b in config.work.stage(stage).prompt or ()
             if b.kind == "file" and binding_applies(b, item)]
    assert bound, f"{stage} binds no file"
    for rel in bound:
        assert _flat(SENTENCES[rel]) in text, (
            f"{stage} (tags {list(tags)}) does not carry {rel}")


@pytest.mark.parametrize("tags, present, absent", [
    (("bug",), SPEC_BUG, SPEC), ((), SPEC, SPEC_BUG)])
def test_spec_carries_one_outline_chosen_by_the_bug_tag(config, tags, present, absent):
    text = _composed(config, stage="spec", tags=tags)
    assert _flat(SENTENCES[present]) in text, f"spec (tags {list(tags)}) lacks {present}"
    assert _flat(SENTENCES[absent]) not in text, f"spec (tags {list(tags)}) carries {absent}"


def test_the_create_work_procedure_carries_its_file(config):
    text = _composed(config, procedure="create-work")
    assert _flat(SENTENCES[".tcw/prompts/procedures/create-work.md"]) in text
