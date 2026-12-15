"""The plugin's guard against a shortened stage prompt: a Claude Code
`PreToolUse` hook on Bash that refuses a pipeline sending `tcw work stage
prompt`'s output into a command that shortens or filters it, and allows
everything else, failing open."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
GUARD = REPO / "scripts" / "stage_prompt_guard.py"

REFUSED = [
    "tcw work stage prompt implement X | head -150",
    "tcw work stage prompt implement X 2>&1 | sed -n 1,80p",
    "tcw -C ../p work stage prompt plan X |& grep foo",
    "cd r && tcw work stage prompt spec X | tail -40",
    ".venv/bin/tcw work stage prompt implement X | head",
    "python3 -m tcw work stage prompt implement X | head",
    "tcw work stage prompt implement X | tee f | head -50",
    "tcw work stage prompt implement X | cat | head",
]

ALLOWED = [
    "tcw work stage prompt implement X",
    "tcw work stage prompt implement X > /tmp/p.md",
    "sed -n 1,80p /tmp/p.md",
    "tcw work show X | head",
    "tcw work stage prompt implement X | tee /tmp/p.md",
    "tcw work stage prompt implement X > f && head -150 f",
    "tcw work comment X <<'MD'\ntcw work stage prompt implement X | head -50\nMD",
    'echo "tcw work stage prompt implement X | head"',
]


def guard(stdin: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(GUARD)], input=stdin,
                          capture_output=True, text=True, timeout=30)


def bash(command: str) -> str:
    """Hook input of the shape Claude Code sends for a Bash call."""
    return json.dumps({"session_id": "s", "hook_event_name": "PreToolUse",
                       "tool_name": "Bash", "tool_input": {"command": command}})


def assert_allowed(result: subprocess.CompletedProcess) -> None:
    assert result.returncode == 0, result.stderr
    assert result.stdout == "", result.stdout


@pytest.mark.parametrize("command", REFUSED)
def test_a_shortening_pipeline_is_refused(command):
    result = guard(bash(command))
    assert result.returncode == 0, result.stderr
    decision = json.loads(result.stdout)["hookSpecificOutput"]
    assert decision["hookEventName"] == "PreToolUse"
    assert decision["permissionDecision"] == "deny"
    reason = decision["permissionDecisionReason"]
    assert "`stage-prompt` skill" in reason
    assert "save it to a file and read the file in parts" in reason


@pytest.mark.parametrize("command", ALLOWED)
def test_anything_else_is_allowed(command):
    assert_allowed(guard(bash(command)))


@pytest.mark.parametrize("stdin", [
    json.dumps({"tool_name": "Read", "tool_input": {"file_path": "/tmp/p.md"}}),
    "{not json",
    bash("tcw work stage prompt implement 'X | head"),
], ids=["not a Bash call", "invalid JSON", "an unbalanced quote"])
def test_input_it_cannot_judge_is_allowed(stdin):
    assert_allowed(guard(stdin))


def test_the_script_is_executable():
    assert GUARD.stat().st_mode & 0o111
