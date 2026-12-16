"""The writing procedures of the taxonomy and capabilities axes (TCW-199).

A project replaces or extends TCW's text for writing one capability record, or
one taxonomy term, under `capabilities.procedures.create` and
`taxonomy.procedures.create`. Each is a list of text bindings in the grammar a
work procedure uses, layered the same way, and printed by
`tcw capabilities procedure create` and `tcw taxonomy procedure create`.

Two differences from a work procedure, both deliberate:

- **No item.** The commands take no work item, so a `when:` condition could
  never match; it is refused rather than silently ignored.
- **The governing project is the one whose store receives the record.** The
  command reads the configuration of the project it runs in, which `-C`
  chooses; nothing here reads a store, so it works where a store is not
  provisioned.

This module sits at the top of the package because the configuration loader
and both axes' command-line modules use it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

#: Each axis's procedure ids. A closed set, like `PROCEDURE_IDS` for work: a
#: project replaces a procedure's text, it cannot add a procedure.
AXIS_PROCEDURE_IDS: dict[str, tuple[str, ...]] = {
    "capabilities": ("create",),
    "taxonomy": ("create",),
}

AXES = tuple(AXIS_PROCEDURE_IDS)


def parse_axis_procedures(values: Mapping, origins: Mapping) -> tuple[dict, list]:
    """`{axis: {id: bindings}}` for the merged configuration `values`, and the
    problems found. An axis or id with nothing written is absent; the caller
    falls back to TCW's own text for it."""
    from tcw.work.config import ConfigProblem, parse_bindings
    problems: list = []
    out: dict = {}
    for axis, ids in AXIS_PROCEDURE_IDS.items():
        section = values.get(axis) if isinstance(values, Mapping) else None
        if not isinstance(section, Mapping) or "procedures" not in section:
            continue
        where = (axis, "procedures")
        raw = section["procedures"]
        if not isinstance(raw, Mapping):
            problems.append(ConfigProblem(where, f"expected a mapping, got "
                                                 f"{type(raw).__name__}"))
            continue
        parsed: dict = {}
        for name, value in raw.items():
            path = (*where, str(name))
            if name not in ids:
                problems.append(ConfigProblem(
                    path, f"unknown procedure; expected one of {', '.join(ids)}"))
                continue
            found: list = []
            bindings = parse_bindings(value, path, "procedure", found,
                                      origins.get(path), origins)
            problems += found
            for index, binding in enumerate(bindings):
                if binding.when is not None:
                    problems.append(ConfigProblem(
                        (*path, index),
                        f"'when' cannot apply here: `tcw {axis} procedure` "
                        f"takes no work item, so a condition could never match"))
            parsed[name] = tuple(b for b in bindings if b.when is None)
        out[axis] = parsed
    return out, problems


def bindings_for(config, axis: str, procedure_id: str) -> tuple:
    """The bindings to compose: the project's, or TCW's own text alone."""
    from tcw.work.config import Binding
    lists = getattr(config, "axis_procedures", None) or {}
    found = lists.get(axis, {}).get(procedure_id)
    if found is None:
        return (Binding("builtin", "", None, None),)
    return found


def run(axis: str, args: Any) -> int:
    """`tcw <axis> procedure <id> [--no-exec]`: print the procedure's text,
    composed with the configuration of the project the command runs in."""
    from tcw import exit as codes
    from tcw.errors import UsageError
    from tcw.store.fs import find_project_root
    from tcw.prompt_output import personal_note, print_resolution, resolved
    from tcw.work.passages import filter_backend
    from tcw.work.resolve import axis_procedure_prompt, packaged_text
    ids = AXIS_PROCEDURE_IDS[axis]
    if args.procedure not in ids:
        raise UsageError(f"unknown procedure '{args.procedure}'; expected one of "
                         f"{', '.join(ids)}")
    root = find_project_root(Path.cwd())
    if root is None:
        # No project, so nothing to compose: TCW's own text, every backend
        # passage removed since there is no backend.
        print(filter_backend(packaged_text("procedures", args.procedure,
                                           axis=axis), None).rstrip())
        return codes.OK
    # The project's own configuration only, read without opening any store or
    # any parent, so an unprovisioned store or a missing parent does not stop
    # it (TCW-199 Design 1.7).
    from tcw.config import effective
    config = effective(root)
    res = resolved(lambda: axis_procedure_prompt(
        config, axis, args.procedure, project_root=root,
        execute=not args.no_exec))
    personal_note(root, (axis, "procedures", args.procedure))
    return print_resolution(res, f"{axis} procedure {args.procedure}",
                            args.no_exec)


def add_procedure_command(g, axis: str) -> None:
    """`tcw <axis> procedure`, registered the same way for both axes."""
    from tcw.cli_help import command
    record = "capability" if axis == "capabilities" else "taxonomy term"
    p = command(g, "procedure",
                help=f"print the instructions for writing a {record}, composed "
                     f"with this project's text",
                prints="the procedure's text", writes="nothing",
                examples=[f"{axis} procedure create",
                          f"{axis} procedure create --no-exec"])
    p.add_argument("procedure",
                   help=f"the procedure's name: {', '.join(AXIS_PROCEDURE_IDS[axis])}")
    p.add_argument("--no-exec", dest="no_exec", action="store_true",
                   help="report what would resolve; prints nothing on stdout")
    p.set_defaults(stores_written=(), func=lambda args: run(axis, args))
