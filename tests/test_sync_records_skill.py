"""The `extras-sync-records` skill: only a person starts it, nothing is written
before the person approves, and the rules it relies on stay where they are
(TCW-205)."""

import re
from pathlib import Path

import yaml

from tests.skill_files import body, front_matter

SKILLS = Path(__file__).resolve().parent.parent / "skills"
SKILL = SKILLS / "extras-sync-records"


def text() -> str:
    return " ".join(body(SKILL / "SKILL.md").split())


def test_only_a_person_starts_it_in_each_harness():
    assert front_matter(SKILL / "SKILL.md")["disable-model-invocation"] is True
    codex = yaml.safe_load((SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8"))
    assert codex == {"policy": {"allow_implicit_invocation": False}}
    assert "If nobody asked for it by name, stop" in text()


def test_no_other_skill_is_kept_for_a_person():
    """The guide says that this is the one skill whose name has to be typed."""
    kept = [path.parent.name for path in SKILLS.glob("*/SKILL.md")
            if front_matter(path).get("disable-model-invocation")]
    assert kept == ["extras-sync-records"]


def test_the_skills_that_point_to_it_send_the_agent_to_a_person():
    for name in ("capabilities", "taxonomy"):
        said = " ".join(body(SKILLS / name / "SKILL.md").split())
        assert re.search(r"ask the person to start the `extras-sync-records` skill", said), name


def test_nothing_is_written_before_approval_and_never_under_check():
    said = text()
    order = [said.index(step) for step in ("## 1. Gather", "## 2. Find", "## 3. Compare",
                                           "## 4. Propose", "## 5. Write what was approved")]
    assert order == sorted(order)
    assert "**Write nothing before the person approves the proposal.**" in said
    assert "stop after step 4: write nothing and ask nothing" in said
    assert "With nobody there to approve, do the same" in said
    assert "Then wait for the answer" in said[order[3]:order[4]]
    writes = re.compile(r"`tcw[^`]* (?:add|set|rm|rename|move|reset)\b")
    assert not writes.search(said[:order[4]])


def test_terms_are_added_before_and_removed_after_what_names_them():
    said = text()
    assert "add terms before the capabilities that name them" in said
    assert "Remove capabilities before the terms they name" in said


def test_a_change_that_is_not_there_is_not_taken_for_one_that_alters_nothing():
    said = text()
    assert "The range is empty once the change has joined the other line" in said
    assert "Then nothing was compared. Say so, and ask which range to take" in said


def test_the_wording_comes_from_each_project_that_gets_a_record():
    for axis in ("capabilities", "taxonomy"):
        assert f"`tcw -C <folder> {axis} procedure create`" in text()


def test_the_change_starts_where_the_two_lines_parted():
    """A plain comparison of both ends would show newer work on the other line
    as removed here, and so propose to remove records that are right."""
    assert "since this work parted from the line of development it will join" in text()


def test_writing_is_left_to_the_skills_that_hold_the_rules():
    said = text()
    for name in ("capabilities-create", "taxonomy-create"):
        assert f"`{name}` skill" in said
    assert not re.search(r"\b(?:Supported|Partial|Missing|Omitted|Gaps)\b", said)
