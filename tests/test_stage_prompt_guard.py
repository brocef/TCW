"""The plugin's guard against a shortened stage prompt: a Claude Code
`PreToolUse` hook on Bash that refuses a pipeline sending `tcw work stage
prompt`'s output into a command that shortens or filters it, and allows
everything else, failing open."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
GUARD = REPO / "scripts" / "stage_prompt_guard.py"
WRAPPER = REPO / "scripts" / "stage_prompt_guard.sh"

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
    "tcw work comment X <<\\MD\ntcw work stage prompt implement X | head -50\nMD",
    'echo "tcw work stage prompt implement X | head"',
]


def guard(stdin: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(GUARD)], input=stdin,
                          capture_output=True, text=True, encoding="utf-8", timeout=30)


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


def test_a_command_too_long_to_split_quickly_is_allowed_at_once():
    """Splitting a command takes time that grows with the square of its
    length, and the hook runs before the call. A shortening pipeline buried in
    a 2 MB command is let through rather than held up until Claude Code's
    hook timeout: the guard fails open."""
    import time
    command = ("echo " + "x" * 2_000_000 +
               "\ntcw work stage prompt implement X | head")
    started = time.monotonic()
    result = guard(bash(command))
    assert_allowed(result)
    assert time.monotonic() - started < 5


def git_mode(path: Path) -> str:
    """The file mode git records for `path`. A Windows file system has no
    executable bits, so the mode that ships is the one in the index."""
    out = subprocess.run(["git", "-C", str(REPO), "ls-files", "-s", "--",
                          path.relative_to(REPO).as_posix()],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return out.split()[0] if out else ""


@pytest.mark.parametrize("script", [GUARD, WRAPPER], ids=lambda p: p.name)
def test_the_script_is_executable(script):
    assert git_mode(script) == "100755"
    if sys.platform != "win32":
        assert script.stat().st_mode & 0o111


# --- the wrapper the hook runs, which finds a working Python ---------------

needs_sh = pytest.mark.skipif(shutil.which("sh") is None, reason="no POSIX sh")


def wrapper(stdin: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["sh", str(WRAPPER)], input=stdin, capture_output=True,
                          text=True, encoding="utf-8", timeout=30, env=env)


def assert_refused(result: subprocess.CompletedProcess) -> None:
    assert result.returncode == 0, result.stderr
    decision = json.loads(result.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"


@needs_sh
def test_the_wrapper_refuses_a_shortening_pipeline():
    assert_refused(wrapper(bash("tcw work stage prompt inbox | head -5")))


@needs_sh
@pytest.mark.parametrize("command", ["ls -la", "tcw work stage prompt inbox"])
def test_the_wrapper_allows_anything_else(command):
    assert_allowed(wrapper(bash(command)))


def _tools_only_path(tmp_path: Path) -> Path:
    """A folder holding only the commands the wrapper needs besides Python, so
    no Python on this machine's PATH can answer for the stub."""
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("sh", "cat", "dirname"):
        found = shutil.which(name)
        if found is None:
            pytest.skip(f"no {name}")
        (tools / name).symlink_to(found)
    return tools


def _stub_python3(tmp_path: Path) -> Path:
    """`python3` as the Windows stand-in behaves: a message, then exit 49."""
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    stub = stubs / "python3"
    stub.write_text("#!/bin/sh\necho 'Python was not found' >&2\nexit 49\n")
    stub.chmod(0o755)
    return stubs


@needs_sh
@pytest.mark.skipif(sys.platform == "win32", reason="builds a PATH of symlinks")
def test_the_wrapper_skips_a_python_that_does_not_run(tmp_path):
    stubs, tools = _stub_python3(tmp_path), _tools_only_path(tmp_path)
    real = tmp_path / "real"
    real.mkdir()
    (real / "python").symlink_to(sys.executable)
    env = {**os.environ, "PATH": os.pathsep.join(map(str, (stubs, real, tools)))}
    assert_refused(wrapper(bash("tcw work stage prompt inbox | head -5"), env))


@needs_sh
@pytest.mark.skipif(sys.platform == "win32", reason="builds a PATH of symlinks")
def test_the_wrapper_allows_the_call_when_no_python_runs(tmp_path):
    stubs, tools = _stub_python3(tmp_path), _tools_only_path(tmp_path)
    env = {**os.environ, "PATH": os.pathsep.join(map(str, (stubs, tools)))}
    assert_allowed(wrapper(bash("tcw work stage prompt inbox | head -5"), env))


# --- macOS: Apple's stand-in `python3`, beside `xcode-select` ---------------
#
# On a Mac, /usr/bin/python3 is one of xcode-select's tool shims: it runs the
# python3 inside the active developer directory, and where there is none it
# can open a dialog offering to install the developer tools. The wrapper
# recognizes it as a Python in the same folder as `xcode-select`. These tests
# put a stub `xcode-select` and a stub stand-in in one folder; the stand-in
# writes a `dialog` file when run, standing for the dialog.

mac_only_stubs = pytest.mark.skipif(sys.platform == "win32",
                                    reason="builds a PATH of symlinks")
PIPELINE = "tcw work stage prompt inbox | head -5"


def _mac(tmp_path: Path, developer_dir: Path | None) -> Path:
    """A folder holding a stub `xcode-select`, whose `-p` prints
    `developer_dir` (or fails when it is None), and a stub stand-in
    `python3` that leaves a `dialog` file behind when run."""
    apple = tmp_path / "apple"
    apple.mkdir()
    selector = apple / "xcode-select"
    if developer_dir is None:
        answer = "echo 'xcode-select: error: unable to get active developer directory' >&2\nexit 2"
    else:
        answer = f"printf '%s\\n' '{developer_dir}'"
    selector.write_text(f"#!/bin/sh\n: > '{apple}/xcode-select-ran'\n{answer}\n")
    selector.chmod(0o755)
    stand_in = apple / "python3"
    stand_in.write_text(f"#!/bin/sh\n: > '{apple}/dialog'\nexit 1\n")
    stand_in.chmod(0o755)
    return apple


def _real(tmp_path: Path, name: str) -> Path:
    real = tmp_path / "real"
    real.mkdir()
    (real / name).symlink_to(sys.executable)
    return real


def _assert_no_dialog(apple: Path) -> None:
    assert not (apple / "dialog").exists(), "the macOS stand-in python3 was run"


def _path(*folders: Path) -> dict:
    return {**os.environ, "PATH": os.pathsep.join(map(str, folders))}


@needs_sh
@mac_only_stubs
def test_the_mac_stand_in_is_not_run_without_developer_tools(tmp_path):
    apple, tools = _mac(tmp_path, None), _tools_only_path(tmp_path)
    result = wrapper(bash(PIPELINE), _path(apple, _real(tmp_path, "python"), tools))
    _assert_no_dialog(apple)
    assert_refused(result)


@needs_sh
@mac_only_stubs
def test_the_mac_stand_in_is_not_run_when_the_developer_folder_has_no_python(tmp_path):
    empty = tmp_path / "Developer"
    empty.mkdir()
    apple, tools = _mac(tmp_path, empty), _tools_only_path(tmp_path)
    result = wrapper(bash(PIPELINE), _path(apple, _real(tmp_path, "python"), tools))
    _assert_no_dialog(apple)
    assert_refused(result)


@needs_sh
@mac_only_stubs
def test_tcws_own_python_is_not_run_when_it_is_the_mac_stand_in(tmp_path):
    apple, tools = _mac(tmp_path, None), _tools_only_path(tmp_path)
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    tcw = bin_ / "tcw"
    tcw.write_text(f"#!{apple}/python3\n")
    tcw.chmod(0o755)
    result = wrapper(bash(PIPELINE),
                     _path(bin_, apple, _real(tmp_path, "python"), tools))
    _assert_no_dialog(apple)
    assert_refused(result)


@needs_sh
@mac_only_stubs
@pytest.mark.parametrize("inside", ["usr/bin/python3",
                                    "Contents/Developer/usr/bin/python3"],
                         ids=["developer folder", "Xcode application folder"])
def test_the_mac_stand_in_is_used_when_the_developer_tools_hold_a_python(tmp_path, inside):
    developer = tmp_path / "Developer"
    python = developer / inside
    python.parent.mkdir(parents=True)
    python.write_text("")
    python.chmod(0o755)
    apple, tools = _mac(tmp_path, developer), _tools_only_path(tmp_path)
    (apple / "python3").unlink()
    (apple / "python3").symlink_to(sys.executable)
    assert_refused(wrapper(bash(PIPELINE), _path(apple, tools)))


@needs_sh
@mac_only_stubs
def test_a_python_outside_the_mac_stand_ins_folder_is_used(tmp_path):
    apple, tools = _mac(tmp_path, None), _tools_only_path(tmp_path)
    result = wrapper(bash(PIPELINE),
                     _path(_real(tmp_path, "python3"), apple, tools))
    _assert_no_dialog(apple)
    assert not (apple / "xcode-select-ran").exists()
    assert_refused(result)


@needs_sh
@mac_only_stubs
def test_an_unrelated_call_does_not_ask_xcode_select(tmp_path):
    apple, tools = _mac(tmp_path, None), _tools_only_path(tmp_path)
    assert_allowed(wrapper(bash("ls -la"), _path(apple, tools)))
    assert not (apple / "xcode-select-ran").exists()


@needs_sh
@mac_only_stubs
def test_the_call_is_allowed_when_only_the_mac_stand_in_is_there(tmp_path):
    apple, tools = _mac(tmp_path, None), _tools_only_path(tmp_path)
    result = wrapper(bash(PIPELINE), _path(apple, tools))
    _assert_no_dialog(apple)
    assert_allowed(result)
