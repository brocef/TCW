"""The two skills that deliver a stage's text under Claude Code:
`stage-prompt`, which loads it into the current agent, and `stage-subagent`,
which hands the stage to a subagent that starts with it. Both run `tcw work
stage prompt` and hold no stage text of their own."""

from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
STAGE_PROMPT = REPO / "skills" / "stage-prompt" / "SKILL.md"
STAGE_SUBAGENT = REPO / "skills" / "stage-subagent" / "SKILL.md"
INJECTION = "!`tcw work stage prompt '$stage' '$item' 2>&1 || true`"


def _split(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    _, front, body = text.split("---\n", 2)
    return yaml.safe_load(front), body


def _flat(text: str) -> str:
    return " ".join(text.split())


@pytest.mark.parametrize("path", [STAGE_PROMPT, STAGE_SUBAGENT],
                         ids=["stage-prompt", "stage-subagent"])
def test_the_one_injected_line_is_the_quoted_stage_prompt(path):
    """The arguments are single-quoted so neither is run as a shell command,
    errors are shown where the agent reads, and a failing command does not
    abort the skill."""
    _, body = _split(path)
    lines = [line for line in body.splitlines() if line.startswith("!`")]
    assert lines == [INJECTION]
    # Claude Code runs an exclamation mark followed by a backtick wherever it
    # appears, so prose that quotes the pair would run a command of its own.
    assert path.read_text(encoding="utf-8").count("!`") == 1


@pytest.mark.parametrize("path", [STAGE_PROMPT, STAGE_SUBAGENT],
                         ids=["stage-prompt", "stage-subagent"])
def test_the_skill_holds_no_stage_text(path):
    """Every line of TCW's stage text comes from the command; a copy in the
    skill would go stale and skip a project's replacement. Blank and short
    lines are ignored, so a stray `---` does not match."""
    skill = {line.strip() for line in path.read_text(encoding="utf-8").splitlines()}
    found = []
    for prompt in sorted((REPO / "tcw" / "work" / "prompts").glob("*.md")):
        for line in prompt.read_text(encoding="utf-8").splitlines():
            if len(line.strip()) >= 30 and line.strip() in skill:
                found.append(f"{prompt.name}: {line.strip()}")
    assert found == []


def test_stage_prompt_front_matter():
    front, _ = _split(STAGE_PROMPT)
    assert front["name"] == "stage-prompt"
    assert front["description"] and front["when_to_use"]
    assert front["arguments"] == ["stage", "item"]
    assert front["allowed-tools"] == "Bash(tcw *)"
    assert front["metadata"]["author"]
    assert front["license"] == "Apache-2.0"
    assert front["dynamic_skill"] is True
    assert "context" not in front


def test_stage_prompt_says_what_to_do_where_nothing_ran():
    """Codex and Pi show the `!` line as text: the fallback says to run it, and
    not to cut its output short."""
    _, body = _split(STAGE_PROMPT)
    flat = _flat(body)
    assert "as literal text" in flat
    assert "Do not truncate the command's output" in flat


def test_the_stage_skills_carry_no_saved_file_paragraph_or_command_summary():
    """TCW-228: both were dropped; the fallback section is the whole of it."""
    for skill in (STAGE_PROMPT, STAGE_SUBAGENT):
        _, body = _split(skill)
        flat = _flat(body)
        assert "saved file" not in flat
        assert "## Document command summary" not in body


def test_stage_prompt_says_an_empty_injection_means_a_silenced_stage():
    _, body = _split(STAGE_PROMPT)
    assert "there are no instructions to follow" in _flat(body)


def test_stage_subagent_front_matter():
    front, _ = _split(STAGE_SUBAGENT)
    assert front["name"] == "stage-subagent"
    assert front["description"] and front["when_to_use"]
    assert front["arguments"] == ["stage", "item"]
    assert front["context"] == "fork"
    assert front["agent"] == "general-purpose"
    assert front["background"] is False
    assert front["allowed-tools"] == "Bash(tcw *)"
    assert front["metadata"]["author"]
    assert front["license"] == "Apache-2.0"
    assert front["dynamic_skill"] is True


def test_stage_subagent_refuses_the_stages_never_handed_over_before_loading():
    _, body = _split(STAGE_SUBAGENT)
    before = _flat(body.split(INJECTION, 1)[0])
    for stage in ("`inbox`", "`request`", "qa"):
        assert stage in before, stage
    assert "a person decides" in before


def test_stage_subagent_carries_the_notes_from_the_session_that_sent_it():
    _, body = _split(STAGE_SUBAGENT)
    assert "$ARGUMENTS" in body


def test_stage_subagent_does_not_move_the_item():
    _, body = _split(STAGE_SUBAGENT)
    sentences = [s for s in _flat(body).split(". ")
                 if "`tcw work advance`" in s and "`tcw work discard`" in s]
    assert sentences, "no sentence names both moves"


def test_stage_subagent_says_what_a_session_that_did_not_fork_does():
    _, body = _split(STAGE_SUBAGENT)
    flat = _flat(body)
    assert "rather than as a subagent's first message" in flat
    assert "`stage-prompt` skill" in flat
