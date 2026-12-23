"""`tcw project config [--origin]` — the configuration a command in this
project actually runs with, every layer merged (TCW-72 Design 8; TCW-115
Design 4), registered by `tcw/project_cli.py`.

The output is YAML that reads back as the merged values, except that a
value under a key ending in `-env` that is not shaped like an environment
variable's name is printed as `(value not shown)`, since it is most likely a
token pasted in by mistake (TCW-72 review finding C1). A value that would
not read back as itself is refused with an error naming its key, and
nothing is printed. Each list
entry is written on one line, so a comment can follow it: `--origin` adds one
after every value and list entry, naming the layer it came from, and a
trailing block of comments lists what a personal file set that was refused or
skipped. Comments change nothing a YAML reader sees.
"""

from __future__ import annotations

import argparse
import base64
import re
import sys
from pathlib import Path
from typing import Any

from tcw import exit as codes
from tcw.errors import NO_PROJECT, BackendError, ConfigError
from tcw.output import path_text

#: A string YAML reads back as itself when written bare: no quoting needed.
_PLAIN = re.compile(r"[A-Za-z0-9_./][A-Za-z0-9_./ -]*")


def _scalar(value: Any) -> str:
    """One value on one line, as YAML reads it back. A string is written bare
    when that reads back as the same string, and otherwise in YAML's own
    double-quoted form, with every character outside plain ASCII escaped. Any
    other value (a number, `.inf`, a date) is written as YAML writes it, so
    it keeps its type."""
    import yaml
    from tcw.store.yaml_source import safe_load
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, bytes):
        # `safe_dump` writes these over several lines; one line keeps the tag.
        return f'!!binary "{base64.b64encode(value).decode("ascii")}"'
    if isinstance(value, (set, frozenset)):
        # Sorted by the written form: a set mixing types cannot sort itself.
        members = sorted((_scalar(m) for m in value))
        return "!!set {" + ", ".join(f"{m}: null" for m in members) + "}"
    if not isinstance(value, str):
        return _one_line(yaml.safe_dump(value))
    if _PLAIN.fullmatch(value) and not value.endswith(" "):
        try:
            if safe_load(value) == value:
                return value
        except yaml.YAMLError:
            pass                       # `...` and the like: quoted below
    return _one_line(yaml.safe_dump(value, default_style='"', width=float("inf")))


def _one_line(dumped: str) -> str:
    """A scalar `yaml.safe_dump` wrote, without the newline and the `...`
    document end it adds."""
    return dumped.split("\n", 1)[0]


def _pairs(value: Any) -> bool:
    """Whether `value` is what YAML's `!!omap` or `!!pairs` reads as: a list of
    (key, value) tuples. It is written back with `!!pairs`, which reads as the
    same list; written as a plain list, each tuple would become a list."""
    return isinstance(value, list) and bool(value) and \
        all(isinstance(e, tuple) and len(e) == 2 for e in value)


def _flow(value: Any) -> str:
    """A mapping or list in YAML's one-line flow form."""
    if _pairs(value):
        return "!!pairs [" + ", ".join("{" + f"{_scalar(k)}: {_flow(v)}" + "}"
                                       for k, v in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{_scalar(k)}: {_flow(v)}"
                               for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(_flow(v) for v in value) + "]"
    # A bare string never holds a comma, bracket, brace, colon or `#`
    # (`_PLAIN`), so it cannot end a flow value early.
    return _scalar(value)


def _entry(value: Any) -> str:
    """A list entry: a mapping of one plain key and value in block form
    (`builtin: true`, `file: a.md`), anything larger in flow form."""
    if isinstance(value, dict) and len(value) == 1:
        (key, inner), = value.items()
        if not isinstance(inner, (dict, list)):
            return f"{_scalar(key)}: {_scalar(inner)}"
    if isinstance(value, (dict, list)):
        return _flow(value)
    return _scalar(value)


def _packaged(path: tuple) -> str | None:
    """The packaged file a built-in entry stands for."""
    if path[:2] == ("work", "stages") and len(path) >= 4 and path[3] == "prompt":
        return f"tcw/work/prompts/{path[2]}.md"
    if path[:2] == ("work", "procedures") and len(path) >= 3:
        return f"tcw/work/procedures/{path[2]}.md"
    if path[:2] == ("work", "choices") and len(path) >= 3:
        return "tcw/work/choices.py"
    if path[0] in ("capabilities", "taxonomy") and path[1:2] == ("procedures",) \
            and len(path) >= 3:
        return f"tcw/{path[0]}/procedures/{path[2]}.md"
    return None


def origin_label(origin, root: Path | None, active_id: str | None) -> str:
    """Where a value came from, in the one shape of TCW-115 Design 4.2:
    `<project>, <layer> <file>`, `<project>, environment <NAME>`, or
    `built-in`. `<file>` is relative to `root`, the active project's, when it
    is inside it. A layer that names no project, the user-wide file among
    them, is the active project's (Design 4.2). `tcw project info` prints the
    same label in parentheses (Design 4.3)."""
    from tcw.config import shown_in
    if origin.layer == "built-in":
        return "built-in"
    project = origin.project or active_id
    if origin.variable is not None:
        return f"{project}, environment {origin.variable}"
    if origin.file is None:
        return f"{project}, {origin.layer}"
    return f"{project}, {origin.layer} {shown_in(origin.file, root)}"


def origin_json(origin, active_id: str | None) -> dict:
    """`origin_label` as JSON (TCW-115 Design 4.3), the file absolute."""
    if origin.layer == "built-in":
        return {"layer": "built-in"}
    project = origin.project or active_id
    if origin.variable is not None:
        return {"project": project, "layer": "environment", "variable": origin.variable}
    return {"project": project, "layer": origin.layer,
            "file": None if origin.file is None else str(Path(origin.file).absolute())}


class _Writer:
    def __init__(self, config, *, origin: bool):
        self.config = config
        self.origin = origin
        self.lines: list[str] = []

    def comment(self, path: tuple, value: Any) -> str:
        """What follows a value: its origin with `--origin`; the packaged file
        for a built-in entry always."""
        packaged = (_packaged(path) if isinstance(value, dict)
                    and value.get("builtin") is True else None)
        parts = []
        if self.origin:
            found = self.config.origins.get(path)
            if found is None and path and isinstance(path[-1], int):
                found = self.config.origins.get(path[:-1])
            if found is not None:
                own = self.config.sources[-1] if self.config.sources else None
                parts.append(origin_label(found, self.config.root, own))
        if packaged:
            parts.append(packaged)
        return f"  # {', '.join(parts)}" if parts else ""

    def mapping(self, values: dict, path: tuple, indent: str) -> None:
        for key, value in values.items():
            here = (*path, key)
            label = f"{indent}{_scalar(key)}:"
            if isinstance(value, dict) and value:
                self.lines.append(label)
                self.mapping(value, here, indent + "  ")
            elif isinstance(value, list) and value:
                pairs = _pairs(value)
                self.lines.append(f"{label} !!pairs" if pairs else label)
                for i, entry in enumerate(value):
                    written = _entry(dict([entry]) if pairs else entry)
                    self.lines.append(f"{indent}  - {written}"
                                      f"{self.comment((*here, i), entry)}")
            else:
                text = "{}" if isinstance(value, dict) else \
                    "[]" if isinstance(value, list) else _scalar(value)
                self.lines.append(f"{label} {text}{self.comment(here, value)}")


#: What is printed in place of a value that is not shown.
HIDDEN = "(value not shown)"


def _secret(key: Any, value: Any) -> bool:
    """A value under a key ending in `-env` that is not shaped like an
    environment variable's name: most likely a token pasted where its
    variable's name belongs, so it is never printed."""
    from tcw.work.jira.config import VARIABLE
    return (isinstance(key, str) and key.endswith("-env") and value is not None
            and not (isinstance(value, str) and VARIABLE.fullmatch(value)))


def _masked(value: Any) -> Any:
    """`value` with every `_secret` in it replaced by `HIDDEN`."""
    if isinstance(value, dict):
        return {k: HIDDEN if _secret(k, v) else _masked(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_masked(v) for v in value]
    if isinstance(value, tuple) and len(value) == 2:
        key, inner = value
        return (key, HIDDEN if _secret(key, inner) else _masked(inner))
    return value


def _differs(read: Any, meant: Any, path: tuple = ()) -> tuple | None:
    """The key path of the first place where `read`, the printed YAML read
    back, is not `meant`, or None when they are the same. Types must match
    too, and `.nan` matches itself."""
    if type(read) is not type(meant):
        return path
    if isinstance(meant, dict):
        if read.keys() != meant.keys():
            return path
        for key, value in meant.items():
            if (found := _differs(read[key], value, (*path, key))) is not None:
                return found
        return None
    if isinstance(meant, (list, tuple)):
        if len(read) != len(meant):
            return path
        for i, (a, b) in enumerate(zip(read, meant)):
            if (found := _differs(a, b, (*path, i))) is not None:
                return found
        return None
    if isinstance(meant, float) and meant != meant:
        return None if read != read else path
    return None if read == meant else path


def _set_aside(config) -> list[str]:
    """One comment line for each value a personal file set that was not used."""
    from tcw.config import dotted, shown_in
    lines = []
    for kind, settings in (("skipped", config.skipped), ("refused", config.refused)):
        for s in settings:
            hidden = s.key_path and str(s.key_path[-1]).endswith("-env")
            value = HIDDEN if hidden else _flow(_masked(s.value))
            if s.file is not None:
                where = shown_in(s.file, config.root)
            elif s.variable is not None:
                # A value from an override variable has no file: name the
                # variable, as the values' own comments do.
                where = f"environment {s.variable}"
            else:
                where = ""
            lines.append(f"# {kind}: {dotted(s.key_path)}: {value} "
                         f"({s.reason}, {path_text(where)})")
    return lines


def render(config, *, origin: bool) -> str:
    """The configuration's merged values as YAML; with `origin`, a comment on
    each value naming its layer and the set-aside block after them. A
    `_secret` is printed as `HIDDEN`: the one value whose printed form is not
    the effective value."""
    import yaml
    from tcw.store.yaml_source import safe_load
    from tcw.config import dotted
    meant = _masked(config.values)
    writer = _Writer(config, origin=origin)
    writer.mapping(meant, (), "")
    text = "\n".join(writer.lines) + "\n"
    # Whatever YAML gave, the output must read back as it: a value written in
    # a form that reads back as something else is refused, not printed.
    try:
        read = safe_load(text)
        wrong = _differs({} if read is None else read, meant)
    except yaml.YAMLError:
        wrong = ()
    if wrong is not None:
        what = dotted(wrong) if wrong else "the configuration"
        raise BackendError(f"cannot print {what}: written as YAML, it does not "
                           f"read back as the same value")
    lines = writer.lines
    if origin:
        lines += _set_aside(config)
    return "\n".join(lines) + "\n"


def _show(args: argparse.Namespace) -> int:
    from tcw.config import effective
    from tcw.store.fs import find_project_root
    root = find_project_root(Path.cwd())
    if root is None:
        raise BackendError(NO_PROJECT)
    config = effective(root)
    # Without `--origin`, a problem stops the command as it stops every
    # other. With it, everything that could be merged is still printed, so a
    # person can find the line that is stopping the others (Design 8.3). A
    # project file that cannot be read leaves nothing to print.
    if config.problems and (not args.origin or config.unreadable):
        raise ConfigError(config.problems)
    # A key the project inherits that cannot be used: what would be printed
    # is not the configuration commands run with, so nothing is (TCW-109
    # Design 7.1). The first undecided key stops it, exit 7; else the first
    # broken one, exit 1.
    from tcw.config import INHERITED_KEYS
    from tcw.errors import InheritedUnavailable
    errors = [config.withheld[key].error() for key in INHERITED_KEYS
              if key in config.withheld]
    for error in errors:
        if isinstance(error, InheritedUnavailable):
            raise error
    if errors:
        raise errors[0]
    sys.stdout.write(render(config, origin=args.origin))
    if config.problems:
        for problem in config.problems:
            print(f"{args._command}: {problem}", file=sys.stderr)
        return codes.ERROR
    return codes.OK

