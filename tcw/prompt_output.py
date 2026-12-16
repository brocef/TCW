"""Printing a composed prompt or procedure, shared by `tcw work stage
prompt`, `tcw work procedure`, `tcw capabilities procedure` and `tcw taxonomy
procedure`, so the four print the same way."""

from __future__ import annotations

import sys
from pathlib import Path

from tcw import exit as codes


def say(line: str) -> None:
    print(line, file=sys.stderr)


def personal_note(root: Path, key_path: tuple) -> None:
    """Say on stderr when a personal file set the list being composed (TCW-72
    Design 7.3). The caller makes sure `root` is the project the command acts
    on: another project's lists never come from this person's files."""
    from tcw.config import effective
    from tcw.output import shown
    config = effective(root)
    named = [shown(f) for f in config.personal_files(key_path)]
    named += config.personal_variables(key_path)
    if named:
        say("note: this prompt was changed by personal configuration: "
            + ", ".join(named))


def print_resolution(res, label: str, no_exec: bool) -> int:
    """The composed text on stdout, or with `--no-exec` the plan on stderr and
    nothing on stdout. `label` names what was composed (`stage spec`); a note
    never starts with the command's words, which mark an error (Design 1.3)."""
    if no_exec:
        say(f"note: {label}: --no-exec, nothing was resolved")
        for entry in res.plan:
            state = "matched" if entry.matched else "skipped (condition)"
            detail = f": {entry.ref}" if entry.kind != "builtin" else ""
            say(f"  {entry.kind} — {state}{detail}")
        return codes.OK
    if res.text:
        print(res.text)
    elif res.plan and not any(entry.matched for entry in res.plan):
        say(f"note: every binding of {label} carries a when: that did not "
            f"match, so nothing resolved")
    return codes.OK


def resolved(compose_call):
    """Run a composition, turning a resolve failure into a `BackendError`."""
    from tcw.errors import BackendError
    from tcw.work.resolve import ResolveError
    try:
        return compose_call()
    except ResolveError as error:
        raise BackendError(str(error)) from None
