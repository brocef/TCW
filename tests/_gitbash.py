"""The bash the plugin's hooks run under: /bin/bash, or Git Bash on Windows.

A bare `bash` on Windows is not that: CreateProcess searches System32 before
PATH, and System32 holds WSL's `bash.exe`.
"""
import subprocess
import sys
from pathlib import Path


def posix_bash() -> str:
    if sys.platform != "win32":
        return "/bin/bash"
    exec_path = subprocess.run(["git", "--exec-path"], capture_output=True,
                               text=True, check=True).stdout.strip()
    # usr\bin\bash.exe, not bin\bash.exe: the latter is a launcher that puts
    # /usr/bin before the PATH it is given, so a stub there never runs.
    return str(Path(exec_path).parents[2] / "usr" / "bin" / "bash.exe")


BASH = posix_bash()

#: The `bash` a person's shell would run: the one on PATH off Windows, as
#: before; BASH on Windows, where a bare `bash` can be WSL's.
BASH_ON_PATH = BASH if sys.platform == "win32" else "bash"


def script_command(script, *args) -> list[str]:
    """How to run a shell script: by its own shebang off Windows, as before,
    so `#!/usr/bin/env bash` picks the bash on PATH; with BASH on Windows,
    which does not read shebangs."""
    head = [BASH] if sys.platform == "win32" else []
    return [*head, str(script), *map(str, args)]


def msys_path(path) -> str:
    """`path` as Git Bash names it (`/c/Users/...`), for a script's text or a
    shebang; the path itself on POSIX."""
    p = Path(path)
    if sys.platform != "win32":
        return str(p)
    drive, rest = p.as_posix().split(":", 1)
    return f"/{drive.lower()}{rest}"


def resolve(name: str, path: str):
    """The `name` a script run under BASH with this PATH would run, as a
    native path; None if there is none. `shutil.which` cannot answer it on
    Windows: it splits on `;` and skips a file without a PATHEXT extension."""
    import shutil
    if sys.platform != "win32":
        return shutil.which(name, path=path)
    r = subprocess.run([BASH, "-c", f'p="$(command -v {name})" && cygpath -w "$p"'],
                       env={"PATH": path}, capture_output=True, text=True)
    return r.stdout.strip() or None


def git_mode(repo, path) -> str:
    """The mode git records for `path`, the one that ships (Windows has no x bit)."""
    out = subprocess.run(["git", "-C", str(repo), "ls-files", "-s", "--",
                          Path(path).relative_to(repo).as_posix()],
                         capture_output=True, text=True, check=True).stdout
    return out.split()[0] if out else ""


def script_file(folder: Path, code: str, name: str = "snippet.sh") -> str:
    """`code` saved as a file for a shell to run.

    Passed as an argument instead (`sh -c code`, `grep -E pattern`), a Git for
    Windows program started from Python does not receive the text written:
    the MSYS runtime rewrites its command line, dropping backslashes and
    quotes. A file reaches it byte for byte, and on every system.
    """
    path = Path(folder) / name
    path.write_text(code, encoding="utf-8", newline="\n")
    return str(path)
