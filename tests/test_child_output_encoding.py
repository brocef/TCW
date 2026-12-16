"""What git and a `pre`/`post` hook print is read as UTF-8, on every platform.

On Windows `text=True` alone decoded a child's output in the system's ANSI
code page (cp1252). A checkout under a folder whose name is not ASCII, such
as a user folder `C:\\Users\\José`, came back from
`git rev-parse --show-toplevel` as `JosÃ©`, a folder that does not exist,
and a hook's `→` was passed on as `â†'`. macOS and Linux read UTF-8 already;
there only a hook's output that is not UTF-8 changes, replaced rather than
stopping `tcw` with a decoding error.
"""

from __future__ import annotations

import subprocess

from tcw.provision import repository_top
from tcw.store.fs import git_root


def _repo(tmp_path):
    top = tmp_path / "Jos\u00e9 \u2192 caf\u00e9"
    top.mkdir()
    subprocess.run(["git", "init", "-q", str(top)], check=True,
                   stdin=subprocess.DEVNULL)
    return top


def test_git_root_finds_a_checkout_under_a_non_ascii_folder(tmp_path):
    top = _repo(tmp_path)
    (top / "sub").mkdir()
    assert git_root(top / "sub").resolve() == top.resolve()


def test_repository_top_finds_a_checkout_under_a_non_ascii_folder(tmp_path):
    top = _repo(tmp_path)
    assert repository_top(top).resolve() == top.resolve()


def _hook(script: str):
    import sys
    from tcw.work.config import Binding
    return Binding("command", f'"{sys.executable}" -c "{script}"')


def test_a_hook_s_utf8_output_is_passed_on_whole(tmp_path, capsys):
    """A `pre` or `post` hook's output is passed on to stderr. It was decoded
    in the system's code page, so on Windows a hook printing `→` in UTF-8 had
    it passed on as `â†'`."""
    import os
    from tcw.work.hooks import run_bindings
    hook = _hook("import sys; sys.stdout.buffer.write('caf\\u00e9 \\u2192 ok'.encode())")
    assert run_bindings([hook], tmp_path, dict(os.environ), 30, "pre") is None
    assert "caf\u00e9 \u2192 ok" in capsys.readouterr().err


def test_a_hook_s_output_that_is_not_utf8_is_replaced_not_fatal(tmp_path, capsys):
    import os
    from tcw.work.hooks import run_bindings
    hook = _hook("import sys; sys.stdout.buffer.write(b'bad \\xff byte')")
    assert run_bindings([hook], tmp_path, dict(os.environ), 30, "pre") is None
    assert "bad \ufffd byte" in capsys.readouterr().err


def test_migrate_s_git_questions_carry_non_ascii_paths_both_ways(tmp_path):
    """`tcw migrate` asks git which paths it ignores, sending them on stdin.
    They went out in the system's code page on Windows: `é` as the wrong
    byte, `→` not at all."""
    from tcw.migrate.plan import _ask_git
    top = _repo(tmp_path)
    (top / ".gitignore").write_text("caf\u00e9 \u2192 *.md\n", encoding="utf-8")
    name = "caf\u00e9 \u2192 x.md"
    out = _ask_git(top, ["check-ignore", "-z", "--stdin"], name + "\0", ok=(0, 1))
    assert out.split("\0")[0] == name


def test_migrate_s_git_failure_names_git_s_reason(tmp_path):
    from tcw.migrate.plan import _GitFailed, _ask_git
    top = _repo(tmp_path)
    import pytest
    with pytest.raises(_GitFailed) as e:
        _ask_git(top, ["no-such-verb"])
    assert "no-such-verb" in str(e.value)


def test_migrate_refuses_a_path_git_holds_that_is_not_utf8(tmp_path):
    """A path in git's answer must decode exactly: one that is not UTF-8 is
    refused by name, not read with a replacement character as another path,
    and not lost (on Windows `text=True` left the whole answer `None`)."""
    import pytest
    from tcw.migrate.plan import _GitFailed, _ask_git
    top = _repo(tmp_path)
    blob = subprocess.run(["git", "-C", str(top), "hash-object", "-w", "--stdin"],
                          input=b"x\n", capture_output=True, check=True).stdout.strip()
    subprocess.run(["git", "-C", str(top), "update-index", "--index-info"],
                   input=b"100644 " + blob + b" 0\tcaf\xe9.md\n", check=True)
    with pytest.raises(_GitFailed) as e:
        _ask_git(top, ["ls-files", "-z"])
    assert "not UTF-8" in str(e.value)


def test_migrate_names_git_s_reason_even_when_it_is_not_utf8(tmp_path):
    """git's own message only has to be readable: a byte that is not UTF-8
    is replaced, and the reason still reaches the user."""
    from tcw.migrate.plan import _GitFailed, _ask_git
    import pytest
    top = _repo(tmp_path)
    with pytest.raises(_GitFailed) as e:
        _ask_git(top, ["-c", "alias.bad=!printf 'caf\\351 went wrong' >&2; exit 3", "bad"])
    assert "caf\ufffd went wrong" in str(e.value)


def test_a_users_ssh_command_that_is_not_utf8_is_still_theirs(tmp_path, monkeypatch):
    """A `core.sshCommand` holding a byte that is not UTF-8 (a path saved in
    a code page) is still the user's own: it must not be replaced by TCW's
    `ssh -o BatchMode=yes`, which happened when git's answer could not be
    decoded."""
    from tcw.store.fs import _no_prompt_env
    config = tmp_path / "gitconfig"
    config.write_bytes(b"[core]\n\tsshCommand = ssh -i C:/Jos\xe9/key\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.delenv("GIT_SSH_COMMAND", raising=False)
    monkeypatch.delenv("GIT_SSH", raising=False)
    assert "GIT_SSH_COMMAND" not in _no_prompt_env()
