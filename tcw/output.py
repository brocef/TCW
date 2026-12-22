"""How every `tcw` command shapes what it prints (TCW-73 Design 1).

stdout carries a command's product and nothing else; everything said to a
person goes to stderr through `say`. The one exception is the line `--limit`
puts above the rows in a terminal (`tcw/limit.py`). A file a command writes or removes is
named on stderr, one line each, with the path as `shown` gives it.
"""

from __future__ import annotations

import json
import os
import sys
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

#: The folder this thread's paths are shown from, when it is not the current
#: one (`showing_from`).
_SHOWN = threading.local()


def say(line: str) -> None:
    """One line of narration on stderr."""
    print(line, file=sys.stderr)


def is_terminal(stream) -> bool:
    """Whether `stream` is a terminal a person reads.

    On Windows `isatty()` is true for every character device, the null
    device `NUL` included, so there a terminal is a console: a handle
    `GetConsoleMode` accepts."""
    try:
        fd = stream.fileno()
    except (AttributeError, OSError, ValueError):
        return False
    if sys.platform != "win32":
        return os.isatty(fd)
    import ctypes
    import msvcrt
    try:
        handle = msvcrt.get_osfhandle(fd)
    except OSError:
        return False
    mode = ctypes.c_uint32()
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetConsoleMode.argtypes = (ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32))
    return bool(kernel32.GetConsoleMode(ctypes.c_void_p(handle), ctypes.byref(mode)))


def path_text(path: object) -> str:
    """`path` as text written for a person names it: with `/` between its
    parts on every system (TCW-229). On Windows that turns each `\\` into
    `/`, which a Windows path can only hold as a separator; elsewhere a `\\`
    is part of a name and is left alone. A value that is not a path is
    formatted as an f-string formats it, so a message may pass any value.
    `sys.platform` is read on each call, so a test can stand in for either
    system."""
    text = os.fspath(path) if isinstance(path, (str, os.PathLike)) else f"{path}"
    return text.replace("\\", "/") if sys.platform == "win32" else text


@contextmanager
def showing_from(folder: str | os.PathLike) -> Iterator[None]:
    """While it is open, `shown` in this thread gives paths relative to
    `folder` rather than to the current directory: what `tcw serve` answers
    is read in a browser, which has no current directory (TCW-135). The
    folder in use before is put back on leaving."""
    before = getattr(_SHOWN, "folder", None)
    _SHOWN.folder = Path(folder)
    try:
        yield
    finally:
        _SHOWN.folder = before


def shown(path: str | os.PathLike) -> str:
    """`path` relative to the current directory, or to the folder that
    `showing_from` names, when it is inside it, else absolute, as `path_text`
    spells it. A relative `path` is one from the current directory either
    way."""
    path = Path(path)
    absolute = path if path.is_absolute() else Path.cwd() / path
    base = getattr(_SHOWN, "folder", None)
    for folder in ((Path.cwd(),) if base is None else (base, base.resolve())):
        try:
            return path_text(absolute.relative_to(folder))
        except ValueError:
            continue
    return path_text(absolute)


def wrote(path: str | os.PathLike) -> None:
    say(f"wrote {shown(path)}")


def removed(path: str | os.PathLike) -> None:
    say(f"removed {shown(path)}")


def created(path: str | os.PathLike) -> None:
    """A folder created empty."""
    say(f"created {shown(path).rstrip('/')}/")


def changed(lines: list[tuple[str, Path]]) -> None:
    """Each `(verb, path)` a store recorded, as `wrote`, `removed` or
    `created` lines."""
    for verb, path in lines:
        {"wrote": wrote, "removed": removed, "created": created}[verb](path)


def left_out(unreadable: dict) -> int:
    """After a listing, each object it left out because its state file's
    version cannot be read, one `<file>: <problem>` line on stderr, and the
    exit code: 1 when there was one (TCW-111 Design 1.5), else 0."""
    for path, problem in sorted(unreadable.items()):
        say(f"{shown(path)}: {problem}")
    return 1 if unreadable else 0


def own_only_line(error: Exception, project_id: str) -> str:
    """The one line a reader prints when it shows a project's own objects
    without their inherited content (TCW-112 Design 3.4)."""
    return (f"warning: {error}; showing only the declarations of project "
            f"'{project_id}' itself")


def own_only(error: Exception, project_id: str) -> None:
    say(own_only_line(error, project_id))


def print_json(key: str | None, value: Any) -> None:
    """Exactly one JSON object on stdout with `"schema": 2` first: `value`
    under `key`, or `value`'s own keys when `key` is None (Design 1.6).

    Schema 2 is TCW 4's: every record names its object by `full-id` and
    `owner` (TCW-110 Design 4.3)."""
    document: dict[str, Any] = {"schema": 2}
    if key is None:
        document.update(value)
    else:
        document[key] = value
    print(json.dumps(document, indent=2))
