"""Running configured `pre` and `post` command bindings.

**Trust model.** `tcw-config.yaml` lives in the user's own repository and is
trusted exactly as much as any other file there — a `Makefile`, a git hook, a
`conftest.py`. Commands run through the shell so pipelines and `&&` work: `sh`
on every system, which on Windows is Git for Windows' (`shell_args`). This is
stated plainly so nobody mistakes it for a sandbox.

`tcw serve` runs no `pre` hooks and moves no item: running configured shell
from an HTTP handler on a button click is a meaningfully worse posture than a
CLI the user invoked deliberately. The one exception is adopting a Jira
ticket, which runs the request stage's `post` hooks, exactly as
`tcw work tickets adopt` does, because the item it makes would otherwise
differ from the one the CLI makes.
"""
import functools
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from tcw import process_tree
from tcw.output import shown
from tcw.work.config import Binding


def _on_path(name: str) -> Path | None:
    """The first `<name>.exe` in a folder on `PATH`. Walked here rather than
    with `shutil.which`, which on Windows also searches the current folder
    first, where a project could have put its own `sh.exe`. An entry Windows
    allows in quotes (`"C:\\Program Files\\Git\\cmd"`) is read without them."""
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        folder = folder.strip().strip('"')
        if os.path.isabs(folder):       # `.` or a relative folder is the current one
            candidate = Path(folder) / f"{name}.exe"
            if candidate.is_file():
                return candidate
    return None


def _git_install(git: Path) -> Path | None:
    """The Git for Windows install that holds `git`, or None. Only the places
    such an install keeps its own `git.exe` count (`cmd/`, `bin/`,
    `mingw64/bin/`), and only a folder that also holds `cmd/git.exe` and an
    `sh.exe`: a `git.exe` anywhere else, such as a shim in
    `C:\\ProgramData\\chocolatey\\bin`, names no install, and climbing from it
    could reach a folder any user may write to, such as `C:\\` or
    `C:\\ProgramData`."""
    folder = git.parent
    roots = []
    if folder.name.lower() in ("cmd", "bin"):
        roots.append(folder.parent)
    if folder.name.lower() == "bin" and folder.parent.name.lower() == "mingw64":
        roots.append(folder.parent.parent)
    for root in roots:
        if (root / "cmd" / "git.exe").is_file() and any(
                (root / sub / "sh.exe").is_file() for sub in ("bin", "usr/bin")):
            return root
    return None


@functools.lru_cache(maxsize=None)
def _windows_sh() -> str | None:
    """A POSIX `sh` on Windows: on `PATH`, or else in the Git for Windows
    install that holds the `git.exe` on `PATH` (`bin/sh.exe`, else
    `usr/bin/sh.exe`). Never `bash`: on Windows a bare `bash` can be WSL's,
    in `System32`. Looked up once per process, so a long-running `tcw serve`
    started before Git was installed runs hooks in cmd until it is
    restarted."""
    found = _on_path("sh")
    if found is not None:
        return str(found)
    git = _on_path("git")
    root = _git_install(git.resolve()) if git is not None else None
    if root is not None:
        for sh in (root / "bin" / "sh.exe", root / "usr" / "bin" / "sh.exe"):
            if sh.is_file():
                return str(sh)
    return None


@functools.lru_cache(maxsize=None)
def _warn_no_sh() -> None:
    """Say, once per process, that cmd runs hooks here (TCW-237): a hook
    written for `sh` runs in cmd without failing, and does something else,
    such as a `pre` hook's `exit 3` after a `;` that cmd never reaches."""
    print("warning: no sh was found on PATH or beside git.exe, so hooks and generate "
          "commands run in cmd.exe, which reads a command written for sh differently; "
          "install Git for Windows, or put its sh on PATH", file=sys.stderr)


def shell_args(command: str) -> tuple[list[str] | str, bool]:
    """`(args, shell)` for `subprocess`: the command through `/bin/sh` on
    macOS and Linux, and through a POSIX `sh` on Windows too, so one hook
    works on all three. Where Windows has none, cmd.exe, as before, and a
    warning says so (`_warn_no_sh`)."""
    if sys.platform == "win32":
        sh = _windows_sh()
        if sh is not None:
            return [sh, "-c", command], False
        _warn_no_sh()
    return command, True


@dataclass(frozen=True)
class HookFailure:
    """The binding that failed, and what to say about it. Its `str()` is the
    message, so a caller that only reports it reads it as text."""

    binding: Binding
    message: str

    def __str__(self) -> str:
        return self.message


def config_dir(binding: Binding, project_root: Path) -> Path:
    """The folder of the file that declared `binding` (TCW-72 Design 6): what
    its relative `file:` path is read from and what `TCW_CONFIG_DIR` names.
    The project root for a binding with no recorded file."""
    origin = binding.origin
    folder = getattr(origin, "folder", None)
    return folder if folder is not None else Path(project_root)


def run_bindings(bindings: list[Binding], project_root: Path, env: dict[str, str],
                 timeout: int, label: str, *,
                 name_origin: bool = False) -> HookFailure | None:
    """Run each command binding in declared order; return the first failure.

    Returns None when everything passed (or there was nothing to run). Stops at
    the first failure — a caller running `pre` hooks needs the remainder skipped,
    and a caller running `post` hooks gains nothing from continuing past one.

    Each command runs from the project root with `TCW_CONFIG_DIR` set to its
    declaring file's folder, so a personal hook can reach its own script.
    With `name_origin`, a failure names that file: a `post` hook may come from
    a personal file, and the person reading the failure needs to know which.

    **Skill bindings are reported, never executed.** The CLI cannot invoke a
    skill; only the agent can. They are surfaced so the agent knows to act, and
    that reporting is `[judgment]` — nothing here can make invocation certain,
    and on a harness that cannot enumerate skills nothing can even confirm the
    skill exists. Do not build anything that depends on such a check firing.
    """
    for binding in bindings:
        if binding.kind == "skill":
            print(f"{label} binding: invoke the {binding.ref} skill "
                  f"(TCW cannot run it for you)", file=sys.stderr)
            continue
        source = ""
        file = getattr(binding.origin, "file", None)
        variable = getattr(binding.origin, "variable", None)
        if name_origin and variable is not None:
            source = f" from {variable}"
        elif name_origin and file is not None:
            source = f" from {shown(file)}"
        args, shell = shell_args(binding.ref)
        try:
            # On Windows a timeout ends what the hook started too (TCW-243).
            r = process_tree.run(
                args, shell=shell, cwd=str(project_root),
                env={**env, "TCW_CONFIG_DIR": str(config_dir(binding, project_root))},
                text=True, encoding="utf-8", errors="replace", timeout=timeout,
                # A hook reads only the stdin it was given, which is none: an
                # inherited descriptor would let it consume the caller's piped
                # intake, or stall to the full timeout and abort the transition.
                stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return HookFailure(binding, f"{label} hook `{binding.ref}`{source} "
                                        f"exceeded the {timeout}s timeout")
        if r.stdout:
            sys.stderr.write(r.stdout)
        if r.stderr:
            sys.stderr.write(r.stderr)
        if r.returncode != 0:
            return HookFailure(binding, f"{label} hook `{binding.ref}`{source} "
                                        f"failed (exit {r.returncode})")
    return None


