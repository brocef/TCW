"""Commands for tests to put in a binding, or to compare with a command TCW
prints.

TCW runs a `command:` or `generate:` binding with `sh` on every system: on
Windows, the `sh` of Git for Windows (TCW-233). So a binding is quoted for
`sh` everywhere. A command TCW prints for a person to run is quoted for the
system's own shell, which on Windows is cmd (TCW-234)."""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
from pathlib import Path


def sh_path(path) -> str:
    """`path` as one word for `sh`, written with `/`."""
    return shlex.quote(Path(path).as_posix())


def hook_command(*argv: str) -> str:
    """`argv` as one command line for a binding, which `sh` runs."""
    return shlex.join(argv)


def python_command(program: str) -> str:
    r"""A binding that runs `program` with this interpreter. On Windows, Git's
    `sh` passes `\\` to a native program as `\`, so a path in `program` is
    written with `/` (`p.as_posix()`)."""
    return hook_command(sys.executable, "-c", program)


def shell_command(*argv: str) -> str:
    """`argv` as one command line for this system's own shell."""
    return subprocess.list2cmdline(argv) if os.name == "nt" else shlex.join(argv)
