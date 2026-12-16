"""The `capabilities-create` and `taxonomy-create` skills, and the move of the
record-writing guidance out of the axis skills (TCW-199 criteria 15-18).

Each moved row of the spec's disposition tables (Design 3.2 and 3.3) is
pinned by a phrase that must now be where the row went and no longer in the
axis skill, so the guidance is said once."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _read(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


def _flat(rel: str) -> str:
    """The file's text with line breaks folded, so a phrase may wrap."""
    return re.sub(r"\s+", " ", _read(rel))


CAP_SKILL = "skills/capabilities/SKILL.md"
TAX_SKILL = "skills/taxonomy/SKILL.md"
CAP_CREATE = "skills/capabilities-create/SKILL.md"
TAX_CREATE = "skills/taxonomy-create/SKILL.md"
CAP_TEXT = "tcw/capabilities/procedures/create.md"
TAX_TEXT = "tcw/taxonomy/procedures/create.md"


# -- criterion 15: the skills themselves ---------------------------------------


@pytest.mark.parametrize("skill, axis", [(CAP_CREATE, "capabilities"),
                                         (TAX_CREATE, "taxonomy")])
def test_c15_each_skill_reads_its_procedure_and_says_how_without_injection(skill, axis):
    text = _read(skill)
    assert "dynamic_skill: true" in text
    assert f"!`tcw {axis} procedure create || true`" in text
    assert "## Document command summary" in text
    assert f"tcw -C <folder> {axis} procedure create" in text


@pytest.mark.parametrize("skill, phrases", [
    (CAP_CREATE, ["whose ledger gets the record", "Look for a contradiction",
                  "has acknowledged", "deliberately does not have it",
                  "folded into another capability is removed",
                  "Link only registered taxonomy", "use `rename` or `move`",
                  "tcw validate"]),
    (TAX_CREATE, ["whose taxonomy gets the term", "Choose the kind by what the term is",
                  "registered before it", "names an interaction area",
                  "use `rename` or `move`", "tcw validate"]),
])
def test_c15_each_skill_carries_the_rules_a_project_cannot_change(skill, phrases):
    text = _flat(skill)
    missing = [p for p in phrases if p not in text]
    assert not missing, missing


# -- criterion 16: each moved row is where it went, and only there ------------


MOVED = [
    # (phrase, where it went, the axis skill it left)
    ("in addition to any useful", CAP_TEXT, CAP_SKILL),
    ("Cross-reference in prose", CAP_TEXT, CAP_SKILL),
    ("has acknowledged", CAP_CREATE, CAP_SKILL),
    ("folded into another capability", CAP_CREATE, CAP_SKILL),
    ("Look for a contradiction", CAP_CREATE, CAP_SKILL),
    ("unregistered", CAP_CREATE, CAP_SKILL),
    ("One entry per distinct concept", TAX_TEXT, TAX_SKILL),
    ("Keep descriptions short", TAX_TEXT, TAX_SKILL),
    ("Skip generic framework nouns", TAX_TEXT, TAX_SKILL),
    ("Nest specializations", TAX_TEXT, TAX_SKILL),
    ("Follow the keys and values the project already uses", TAX_TEXT, TAX_SKILL),
    ("Cross-reference in prose", TAX_TEXT, TAX_SKILL),
    ("names an interaction area", TAX_CREATE, TAX_SKILL),
    ("Choose the kind", TAX_CREATE, TAX_SKILL),
]


@pytest.mark.parametrize("phrase, went, left", MOVED)
def test_c16_moved_guidance_is_said_once(phrase, went, left):
    assert phrase.casefold() in _flat(went).casefold(), f"{phrase!r} not in {went}"
    assert phrase.casefold() not in _flat(left).casefold(), f"{phrase!r} still in {left}"


@pytest.mark.parametrize("rel, skill", [
    (CAP_SKILL, "capabilities-create"),
    (TAX_SKILL, "taxonomy-create"),
    ("skills/work/SKILL.md", "capabilities-create"),
    ("skills/work/SKILL.md", "taxonomy-create"),
    ("tcw/work/procedures/unattended-work.md", "capabilities-create"),
])
def test_c16_every_place_a_record_is_written_names_the_new_skill(rel, skill):
    assert f"`{skill}`" in _read(rel)


@pytest.mark.parametrize("rel, skill", [(CAP_SKILL, "capabilities-create"),
                                        (TAX_SKILL, "taxonomy-create")])
def test_c16_the_axis_skills_require_the_new_skill(rel, skill):
    assert f"REQUIRED SUB-SKILL: Use the `{skill}` skill" in _flat(rel)


def test_c16_the_implement_prompt_names_the_commands_for_agents_without_skills():
    """The prompt names the commands rather than the skills: it must work
    without the plugin, and it is held to 60 lines."""
    text = _flat("tcw/work/prompts/implement.md")
    assert "tcw capabilities procedure create" in text
    assert "tcw taxonomy procedure create" in text


# -- criterion 17: seeding follows the project's instructions -----------------


@pytest.mark.parametrize("rel, axis", [
    ("skills/setup/references/capabilities.md", "capabilities"),
    ("skills/setup/references/taxonomy.md", "taxonomy"),
])
def test_c17_the_setup_references_read_the_procedure(rel, axis):
    assert f"tcw {axis} procedure create" in _read(rel)


# -- criterion 18: the keys are documented where configuration is -------------


def test_c18_the_configuration_reference_and_guide_name_the_keys():
    work = _read("skills/configure/references/work.md")
    personal = _read("skills/configure/references/personal.md")
    guide = _read("docs/guide/configuration.md")
    for key in ("capabilities.procedures.*", "taxonomy.procedures.*"):
        assert f"### `{key}`" in work
        assert f"`{key}`" in personal
    assert "capabilities.procedures" in guide and "taxonomy.procedures" in guide
    assert "work.md#capabilitiesprocedures" in guide
