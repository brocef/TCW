"""Carrying out a plan's local steps, phases A to E (TCW-116 Design 2.4-2.8).

Every change goes through four functions (Decided 7): `_write` (one file,
atomically, then read back), `_move` (one rename, never a copy), `_delete`
and `_mkdir`. A run following a progress record walks the recorded steps in
order: a step whose result is on disk is skipped, one whose input is still as
recorded is done, and any other stops the run before it with blocker B17
(Design 2.7). A step that fails stops the run with `MigrateStopped`, which
says what was done and what was not; an operating-system error becomes one
too, so the instruction to run again is never lost (Decided 21).

Nothing here imports anything of Jira: phase F is a function the Jira half
hands over (Decided 19).
"""

from __future__ import annotations

import errno
import os
from pathlib import Path
from typing import Callable

from tcw.migrate import progress
from tcw.migrate.model import (ABSENT, Blocker, Delete, Move, Plan, Report, Step,
                               Write, digest, file_digest, resolve)
from tcw.store import fs
from tcw.store.config_edit import read_text
from tcw.output import path_text

DONE, TODO, CHANGED = "done", "todo", "changed"

Say = Callable[[Step], None]


class MigrateStopped(Exception):
    """A local step failed partway: the run stops, and running it again
    finishes it (Design 2.7). `not_done` are the steps left, in order."""

    def __init__(self, reason: str, not_done: list[Step] | None = None):
        super().__init__(reason)
        self.reason = reason
        self.not_done = list(not_done or [])


class MigrateRefused(Exception):
    """A run following a progress record found something not as recorded:
    blocker B17, before any more is written."""

    def __init__(self, blocker: Blocker, not_done: list[Step]):
        super().__init__(blocker.why)
        self.blocker = blocker
        self.not_done = not_done


def cross_device_message(old: str, new: str) -> str:
    """Design 2.5's refusal of a move between two filesystems."""
    return (f"{old} and {new} are on different filesystems; tcw migrate does not "
            f"copy across them: move it by hand, keeping its contents, then run "
            f"'tcw migrate' again")


# ---------------------------------------------------------------------------
# The four writes


def _mkdir(path: Path) -> None:
    """Make `path` and each missing folder above it, one at a time, so that
    each folder made is one write."""
    missing = []
    while not path.is_dir():
        missing.append(path)
        path = path.parent
    for folder in reversed(missing):
        folder.mkdir(exist_ok=True)


def _write(path: Path, text: str) -> None:
    """Write `text` to `path` in one atomic write, through the store's
    writer, then read it back; a file that does not read back as written
    stops the run, so nothing that waits for it is deleted."""
    _mkdir(path.parent)
    fs._atomic_write_all([(path, text)])
    if read_text(path) != text:
        raise MigrateStopped(f"{path_text(path)} does not read back as it was written")


def _move(old: Path, new: Path, shown: tuple[str, str]) -> None:
    """One rename. Across two filesystems it stops, and copies nothing."""
    _mkdir(new.parent)
    try:
        os.rename(old, new)
    except OSError as error:
        if error.errno == errno.EXDEV:
            raise MigrateStopped(cross_device_message(*shown)) from None
        raise


def _delete(path: Path) -> None:
    try:
        path.unlink()
    except PermissionError as error:
        # A read-only file too, on Windows as elsewhere (TCW-236).
        from tcw.removal import retry_read_only
        retry_read_only(os.unlink, path, error)


# ---------------------------------------------------------------------------
# Where each step stands


def _files_of(path: Path) -> set[tuple[str, str]] | None:
    """`(path within it, digest)` of each file at `path`, or None when nothing
    is there."""
    if path.is_symlink() or path.is_file():
        return {("", file_digest(path))}
    if not path.is_dir():
        return None
    found = set()
    for dirpath, _, filenames in os.walk(path):
        for name in filenames:
            inner = Path(dirpath) / name
            found.add((inner.relative_to(path).as_posix(), file_digest(inner)))
    return found


def state(step: Step, root: Path) -> str:
    """`DONE` when the step's result is on disk, `TODO` when what it reads is
    still as recorded, else `CHANGED` (Design 2.7)."""
    return _where(step, root)[0]


def _where(step: Step, root: Path) -> tuple[str, str | None]:
    """`state`, and for `CHANGED` the path found not as recorded."""
    if isinstance(step, Write):
        now = file_digest(resolve(root, step.path))
        if now == digest(step.text):
            return DONE, None
        if now != step.expect:
            return CHANGED, step.path
        for path, recorded in step.reads:
            if file_digest(resolve(root, path)) != recorded:
                return CHANGED, path
        return TODO, None
    if isinstance(step, Move):
        old, new = resolve(root, step.old), resolve(root, step.new)
        recorded = set(step.files)
        old_files, new_files = _files_of(old), _files_of(new)
        if old_files is None and new_files == recorded:
            return DONE, None
        if old_files == recorded and new_files is None:
            return TODO, None
        return CHANGED, step.old
    path = resolve(root, step.path)
    if not path.exists() and not path.is_symlink():
        return DONE, None
    if step.digest is not None and file_digest(path) != step.digest:
        return CHANGED, step.path
    if step.waits_for is not None and \
            file_digest(resolve(root, step.waits_for)) != step.waits_digest:
        return CHANGED, step.waits_for
    return TODO, None


# ---------------------------------------------------------------------------
# What to do about a file changed after a run stopped (TCW-159)
#
# A file is only ever found changed because something other than the run
# changed it after the progress record was written, so every piece of advice
# keeps that change: the changed file is copied outside the project first,
# and the advice never restores the whole project or deletes the record
# without first copying the whole project folder. Each piece is written once,
# so every text says each thing the same way.

#: Copy the changed file or folder out first, keeping its path, so that the
#: copies of two files with one name, from two rounds, do not overwrite each
#: other.
KEEP = ("copy {path}, if it still exists, outside the project, keeping its path "
        "within the project (for example to {path} under a folder beside the "
        "project), and keep every copy until the migration and your re-applied "
        "changes are finished; if you deleted {path}, note that you did")
#: Where the content to put back exists nowhere: the record holds digests of
#: the files the run read, not their contents.
NONE = ("if neither version control nor a copy from before migrating holds it, stop here and do "
        "not run 'tcw migrate' again to recover: {record} holds only digests of "
        "the files the run read, not their contents, so nothing can bring them back")
#: The change is made again at the migrated file, never by copying the kept
#: copy over it. Only where the kept copy is a file as it was before the run
#: (`BEFORE`) is it said to be in the old format.
_REAPPLY = ("then re-apply your change by editing the file the migration made, not "
            "by copying your kept copy over it{why}; if your change was deleting a "
            "file, delete the file the migration made from it")
REAPPLY = _REAPPLY.replace("{why}", "")
REAPPLY_OLD_FORMAT = _REAPPLY.replace("{why}", " (that copy is in the old format)")
LOSE = ("restoring the whole project or deleting {record} would lose every change "
        "made since the run stopped")
#: Before restoring the whole project or deleting the record: nothing can be
#: committed during a migration, so work from before it may be uncommitted.
WHOLE_FOLDER = ("first copy the whole project folder, including files version "
                "control does not track, to a place outside it, and keep that copy "
                "until the migration and your re-applied changes are finished")

BEFORE = ("{path} changed after the run stopped, and nothing was written; to finish "
          "without losing that change, first " + KEEP + "; put {path} back as it was "
          "before 'tcw migrate' first ran, from version control or the copy made before "
          "migrating (" + NONE + "); run 'tcw migrate' again; "
          + REAPPLY_OLD_FORMAT + "; " + LOSE)
#: Added to `BEFORE` for a move whose old and new places are both gone: the
#: person deleted the new place too, and the re-run moves it there again.
BOTH_GONE = ("; {new}, where the run moves {old}, does not exist either: once the "
             "run finishes, if your change was deleting it, delete {new}")
NEW = ("{path} changed after the run stopped, and nothing was written; {path} did "
       "not exist before the run, so to finish without losing that change, first "
       + KEEP + ", then remove {path} from the project; run 'tcw migrate' again, "
       "which writes it; " + REAPPLY + "; " + LOSE)
#: A file the run wrote that a re-run cannot write again: one written in
#: phase A, which a re-run does not walk, or one whose 3.x input the run has
#: since deleted. The record accepts it only as that write left it, and holds
#: that text; `{run}` (`_written`) names each shell of this system with the
#: command (`_write_back`) that writes it back exactly there.
WRITTEN = ("{path} changed after the run wrote it, and nothing was written; to "
           "finish without losing that change, first " + KEEP + "; put {path} back "
           "exactly as the run wrote it: that text is in {record}, as the 'text' of "
           "the step whose 'write' is {path} and whose 'phase' is {phase}, and, run "
           "from the project folder {run} writes it back; run 'tcw migrate' "
           "again; " + REAPPLY + "; " + LOSE)
#: Where `_write_back`'s command runs on macOS and Linux.
POSIX_SHELL = "in a POSIX shell"
MOVED = ("{new} changed after the run moved {old} there, and nothing was written; "
         "to finish without losing that change, first " + KEEP.replace("{path}", "{new}")
         + "; put the files in {new} back as they were in {old} before the run, from "
         "version control or the copy made before migrating (" + NONE + "); run 'tcw migrate' "
         "again; " + REAPPLY + "; " + LOSE)
LAST_RESORT = ("{path} changed after the run stopped, and nothing was written; "
               + WHOLE_FOLDER + "; then restore the project from version control or "
               "the copy made before migrating (" + NONE + ", and the steps left must be done "
               "by hand from the findings of 'tcw validate'); delete {record}; run "
               "'tcw migrate' again; " + REAPPLY)


def _write_back(path: str, phase: str, record: str) -> list[tuple[str, str]]:
    """For each shell of this system, where it runs and the command that
    writes `path` back exactly as the recorded write of `phase` left it: the
    record keeps that text as a YAML string, which is easy to copy out wrong
    by hand. The command names the Python tcw itself runs under, which has
    PyYAML (a plain `python3` usually does not, tcw being installed with
    pipx), and is quoted so that it runs as printed whatever the path holds:
    in a POSIX shell on macOS and Linux, and on Windows in Command Prompt
    (`for_command_prompt`) and in PowerShell (`for_powershell`), each quoted
    for its own shell (TCW-235).

    On Windows the program holds no `"`, which Windows PowerShell 5.1 passes
    to a program wrongly, and nothing but printable ASCII: its strings are
    single-quoted Python literals (`_python_text`)."""
    import shlex
    import sys
    if os.name != "nt":
        text = _json_text
        program = ("import yaml; s = next(s for s in yaml.safe_load(open("
                   f"{text(record)}, encoding=\"utf-8\"))[\"steps\"] if s.get(\"write\") == "
                   f"{text(path)} and s[\"phase\"] == {text(phase)}); open("
                   f"{text(path)}, \"w\", encoding=\"utf-8\", newline=\"\").write(s[\"text\"])")
        return [(POSIX_SHELL, shlex.join([sys.executable, "-c", program]))]

    text = _python_text
    program = ("import yaml; s = next(s for s in yaml.safe_load(open("
               f"{text(record)}, encoding='utf-8'))['steps'] if s.get('write') == "
               f"{text(path)} and s['phase'] == {text(phase)}); open("
               f"{text(path)}, 'w', encoding='utf-8', newline='').write(s['text'])")
    argv = [sys.executable, "-c", program]
    return [("in Command Prompt", for_command_prompt(argv)),
            ("in PowerShell", for_powershell(argv))]


def _json_text(value: str) -> str:
    """`value` as a double-quoted Python string literal: what `json.dumps`
    writes, which is also Python, except for a character outside the Basic
    Multilingual Plane. JSON writes that as a surrogate pair, which Python
    reads as two characters, so here it is `\\UXXXXXXXX` (TCW-244). Every
    other value is written exactly as `json.dumps` writes it."""
    import json
    return '"' + "".join(f"\\U{ord(ch):08x}" if ord(ch) > 0xFFFF else json.dumps(ch)[1:-1]
                         for ch in value) + '"'


def _python_text(value: str) -> str:
    """`value` as a single-quoted Python literal of printable ASCII only:
    `\\` and `'` escaped, and every other character outside printable ASCII
    written as `\\xNN`, `\\uNNNN` or `\\UNNNNNNNN`, a lone surrogate included
    (TCW-235 review round 1, finding 3). So no shell's code page, and no
    quote character of PowerShell's, can change it on the way."""
    out = []
    for ch in value:
        if ch in "\\'":
            out.append("\\" + ch)
        elif " " <= ch <= "~":
            out.append(ch)
        elif ord(ch) < 0x100:
            out.append(f"\\x{ord(ch):02x}")
        elif ord(ch) < 0x10000:
            out.append(f"\\u{ord(ch):04x}")
        else:
            out.append(f"\\U{ord(ch):08x}")
    return "'" + "".join(out) + "'"


def for_command_prompt(argv: list[str]) -> str:
    """`argv` as one line typed at Command Prompt. Every argument is put in
    `"…"`, so cmd reads none of `& | < > ^ ( )` in it as its own. A `%` is
    written `"%"`: the quote closes before it and opens again after it, so in
    a `%name%` the text cmd finds between the two `%` is `"name"`, quotes
    included, the name of no variable, and cmd leaves it as it is. The C
    runtime joins the pieces into one argument. A run of `\\` before a quote
    the quoting adds is doubled, so the C runtime does not read `\\"` as a
    quote in the text. An argument holding `"` is refused: to cmd every `"`
    opens or closes a quote, `\\"` included.

    A `!` is left as it is. Where delayed expansion is on (`cmd /V:ON`, or
    the registry's `DelayedExpansion`), cmd expands a `!name!` even inside
    quotes, and no quoting stops it there that also works where it is off,
    as it is by default (TCW-235 review round 1, finding 2)."""
    line = []
    for argument in argv:
        if '"' in argument:
            raise ValueError("cannot quote an argument holding '\"' for Command Prompt: "
                             f"{argument!r}")
        pieces = []
        for piece in argument.split("%"):
            ending = len(piece) - len(piece.rstrip("\\"))
            pieces.append('"' + piece + "\\" * ending + '"')
        line.append("%".join(pieces))
    return " ".join(line)


def for_powershell(argv: list[str]) -> str:
    """`argv` as one line typed at PowerShell: `& ` and every argument in
    `'…'`, with each single quote doubled: `'`, and the `‘ ’ ‚ ‛` PowerShell
    also reads as one (TCW-235 review round 1, finding 1). Inside single
    quotes PowerShell expands nothing (`$`, a backtick, `%`). An argument
    Windows PowerShell 5.1 would pass to the program changed is refused: one
    holding `"`, one ending in
    `\\` (passed as `"…\\"` when it holds a space, which the C runtime reads
    as an escaped quote), and an empty one (dropped)."""
    for argument in argv:
        if '"' in argument or argument.endswith("\\") or not argument:
            raise ValueError("cannot quote this argument for Windows PowerShell 5.1, "
                             f"which would pass it changed: {argument!r}")
    return "& " + " ".join("'" + "".join(ch * 2 if ch in _SINGLE_QUOTES else ch
                                         for ch in argument) + "'" for argument in argv)


#: The characters PowerShell reads as a single quote: in a single-quoted
#: string each one ends it, unless doubled.
_SINGLE_QUOTES = "'\u2018\u2019\u201a\u201b"


def _written(path: str, phase: str, record: str) -> str:
    commands = _write_back(path, phase, record)
    run = ", or ".join(f"{where}, `{command}`" for where, command in commands)
    # Two commands close with a comma, as a list does; one, as before TCW-235.
    return WRITTEN.format(path=path, record=record, phase=phase,
                          run=run + ("," if len(commands) > 1 else ""))


def _touches(step: Step, path: str) -> bool:
    if isinstance(step, Write):
        return step.path == path
    if isinstance(step, Move):
        return any(path == place or path.startswith(place + "/")
                   for place in (step.old, step.new))
    return step.path == path


def advice(step: Step, where: str, root: Path, steps: list[Step]) -> str:
    """What to do about `where`, found changed at `step` after a run stopped:
    the `fix` of its B17, for `tcw migrate` and `tcw validate` alike. `steps`
    is the whole record, phase A included, since whether a file existed
    before the run is decided by the first step that touches it."""
    record = progress.PROGRESS
    if isinstance(step, Move):
        old = _files_of(resolve(root, step.old))
        new = _files_of(resolve(root, step.new))
        if old is None and new is not None:
            return MOVED.format(old=step.old, new=step.new, record=record)
        if old is not None and new is not None:
            return LAST_RESORT.format(path=where, record=record)
        before = BEFORE.format(path=where, record=record)
        if old is None:
            # Both places gone. Whether the run had moved the folder (and the
            # person deleted the new place) or the person deleted the old one
            # before the move, the record cannot say, so the sentence is
            # worded to be true either way. With the old place still there,
            # the move has not happened and the new place is expected absent.
            return before + BOTH_GONE.format(old=step.old, new=step.new)
        return before
    if isinstance(step, Delete) and where != step.path:
        # The 4.0 file a deletion waits for, which no remaining step writes.
        return LAST_RESORT.format(path=where, record=record)
    if isinstance(step, Write) and where == step.path and any(
            file_digest(resolve(root, path)) != recorded for path, recorded in step.reads):
        # This write's own result was changed, and what it was planned from is
        # gone or changed too (the usual case: phase C wrote the state file,
        # then deleted its 3.x meta.yaml), so the re-run cannot write it again.
        return _written(where, step.phase, record)
    at = next((i for i, s in enumerate(steps) if s is step), len(steps))
    # A write a re-run does not walk (phase A) whose result this step reads.
    written = [s for s in steps[:at] if isinstance(s, Write) and s.path == where
               and s.phase == "A" and step.phase != "A"]
    if written:
        return _written(where, written[-1].phase, record)
    first = next((s for s in steps if _touches(s, where)), None)
    if isinstance(first, Write) and first.expect == ABSENT:
        return NEW.format(path=where, record=record)
    return BEFORE.format(path=where, record=record)


def _changed_blocker(step: Step, where: str, root: Path, steps: list[Step]) -> Blocker:
    fix = advice(step, where, root, steps)
    recorded = f"is not as {progress.PROGRESS} recorded it"
    if isinstance(step, Move):
        return Blocker("B17", where, f"{recorded} when it planned to move it to "
                       f"{step.new}", fix)
    if isinstance(step, Delete):
        if where == step.path:
            return Blocker("B17", where, f"{recorded}, so it is not deleted", fix)
        return Blocker("B17", where, f"{recorded}; {path_text(step.path)} is deleted only once "
                       f"it is", fix)
    if where != step.path:
        return Blocker("B17", where, f"{recorded}; {path_text(step.path)} was planned from it",
                       fix)
    return Blocker("B17", where, recorded, fix)


def _perform(step: Step, root: Path) -> None:
    if isinstance(step, Write):
        _write(resolve(root, step.path), step.text)
    elif isinstance(step, Move):
        _move(resolve(root, step.old), resolve(root, step.new), (step.old, step.new))
    else:
        _delete(resolve(root, step.path))


def _foreseen(steps: list[Step], root: Path) -> tuple[int, str] | None:
    """The first step that will be found changed when its turn comes, and
    the path found so, or None: each step judged against the disk as the
    steps before it will leave it, so a hand edit anywhere stops the run
    before it writes anything more (Design 2.2, 2.7)."""
    after: dict[str, str] = {}
    moving: list[Move] = []

    def now(rel: str) -> str:
        if rel in after:
            return after[rel]
        for move in moving:
            if rel == move.new or rel.startswith(move.new + "/"):
                inner = rel[len(move.new) + 1:]
                return dict(move.files).get(inner, ABSENT)
        return file_digest(resolve(root, rel))
    for i, step in enumerate(steps):
        if isinstance(step, Move):
            found, where = _where(step, root)
            if found == CHANGED:
                return i, where
            if found == TODO:
                moving.append(step)
            continue
        if isinstance(step, Write):
            here = now(step.path)
            if here != digest(step.text):
                if here != step.expect:
                    return i, step.path
                for path, recorded in step.reads:
                    if now(path) != recorded:
                        return i, path
            after[step.path] = digest(step.text)
            continue
        here = now(step.path)
        if here != ABSENT:
            if step.digest is not None and here != step.digest:
                return i, step.path
            if step.waits_for is not None and now(step.waits_for) != step.waits_digest:
                return i, step.waits_for
        after[step.path] = ABSENT
    return None


def run_local(steps: list[Step], root: Path, say: Say,
              everything: list[Step] | None = None) -> None:
    """Walk `steps` in order: skip each done one, refuse at the first changed
    one (B17), and otherwise do it, saying each change as it is made. A step
    that will be found changed refuses the run before any step is done.
    `everything` is the whole plan, for B17's advice (`advice`)."""
    everything = steps if everything is None else everything
    foreseen = _foreseen(steps, root)
    if foreseen is not None:
        i, where = foreseen
        raise MigrateRefused(_changed_blocker(steps[i], where, root, everything),
                             steps[i:])
    for i, step in enumerate(steps):
        found, where = _where(step, root)
        if found == DONE:
            continue
        if found == CHANGED:
            raise MigrateRefused(_changed_blocker(step, where, root, everything),
                                 steps[i:])
        try:
            _perform(step, root)
        except MigrateStopped as stop:
            raise MigrateStopped(stop.reason, steps[i:]) from None
        except OSError as error:
            raise MigrateStopped(str(error), steps[i:]) from None
        say(step)


def apply(plan: Plan, root: Path, say: Say) -> None:
    """Carry out `plan`'s local steps: phase A's writes (the record, then the
    ignore line), then the progress record, then phases B to E, then the
    progress record deleted last (Design 2.4; Decided 5)."""
    first = [s for s in plan.steps if s.phase == "A"]
    rest = [s for s in plan.steps if s.phase != "A"]
    run_local(first, root, say, plan.steps)
    record = Write(progress.PROGRESS, "A", ABSENT, progress.dump(plan))
    try:
        _write(resolve(root, record.path), record.text)
    except MigrateStopped as stop:
        raise MigrateStopped(stop.reason, rest) from None
    except OSError as error:
        raise MigrateStopped(str(error), rest) from None
    _finish(rest, root, say, plan.steps)


def follow(steps: list[Step], root: Path, say: Say) -> None:
    """Finish a run that stopped, from its progress record's steps. Phase A
    was finished before the record was written, and a later phase may write
    the same file again (`.tcw/.gitignore`), so phase A is not walked."""
    _finish([s for s in steps if s.phase != "A"], root, say, steps)


def _finish(steps: list[Step], root: Path, say: Say, everything: list[Step]) -> None:
    run_local(steps, root, say, everything)
    path = resolve(root, progress.PROGRESS)
    try:
        _remove_emptied(steps, root)
        if path.exists():
            _delete(path)
    except OSError as error:
        raise MigrateStopped(str(error), [Delete(progress.PROGRESS, "E", None)]) from None


def _remove_emptied(steps: list[Step], root: Path) -> None:
    """Remove each folder a move or a deletion left empty (an override's
    folder, C14, once its entries moved and its 3.x state file is
    deleted), and each folder above it left empty in
    turn, stopping at the first that holds anything and never removing the
    project's root or a folder above it. 4.0's `tcw validate` reports an
    empty folder in a store as holding no object. Run after every step, on
    each run that finishes, so a run stopped here removes them the next
    time."""
    top = Path(root).resolve()
    for step in steps:
        if not isinstance(step, (Move, Delete)):
            continue
        folder = resolve(root, step.old if isinstance(step, Move) else step.path).parent
        while not folder.exists() and folder != folder.parent:
            folder = folder.parent            # removed by an earlier run
        while folder.is_dir() and not any(folder.iterdir()):
            here = folder.resolve()
            if here == top or here in top.parents:
                break
            try:
                folder.rmdir()
            except PermissionError as error:
                # A read-only folder too, on Windows as elsewhere (TCW-236).
                from tcw.removal import retry_read_only
                retry_read_only(os.rmdir, folder, error)
            folder = folder.parent


def refusal(steps: list[Step], root: Path) -> Blocker | None:
    """B17 for a run following a progress record, found before anything is
    written; None when none would be found. For a dry run."""
    rest = [s for s in steps if s.phase != "A"]
    foreseen = _foreseen(rest, root)
    if foreseen is None:
        return None
    return _changed_blocker(rest[foreseen[0]], foreseen[1], root, steps)


def pending(steps: list[Step], root: Path) -> list[Step]:
    """The steps of a progress record not yet done, for a dry run."""
    return [step for step in steps if step.phase != "A" and state(step, root) != DONE]


# ---------------------------------------------------------------------------
# The check after the run (Design 2.1, 2.9; Decided 13)

#: How a 4.0 finding's kind is told from its message, for each kind a report
#: predicts.
KINDS = {"not_tags": "'not_tags'", "id": "is not its folder's name",
         "resources": "resources/", "mention": "names ",
         "legacy": "is a TCW 3.x project",
         "load-order": "load order: no order keeps every project's own order"}


def _same_file(a: str, b: str, root: Path) -> bool:
    return resolve(root, a).resolve() == resolve(root, b).resolve()


def check_after(root: Path, predicts: list[tuple[str, str]], *, work: bool
                ) -> tuple[list[Report], bool]:
    """4.0's offline `tcw validate` of the project as now written, each
    finding no report predicts listed as A12 in 4.0's words (one 3.x gave,
    or one from a check 4.0 makes and 3.x did not, such as an override's
    combined fields), and whether the check stopped at the project graph (a
    related project still TCW 3.x, which A8 predicts), so that this project's
    own findings were never reached. A finding is predicted by a report naming its file and its
    kind; one in the same file but of another kind is not. `work=False`
    leaves out the work-store checks, which would open the Jira backend
    (Design 1.1). The configuration read so far is dropped first, since the
    run has just rewritten it: the command is ended and another begun. A
    caller with no command open (a library caller, or a test) is left with
    none open, or every later registry and configuration read in the process
    would be served from this check's (TCW-215)."""
    from tcw import config as layered
    outside = layered.command_state() is None
    try:
        layered.end_command()
        layered.begin_command()
        return _check_after(root, predicts, work=work)
    finally:
        if outside:
            layered.end_command()


def _check_after(root: Path, predicts: list[tuple[str, str]], *, work: bool
                 ) -> tuple[list[Report], bool]:
    """`check_after`'s check, inside the command it began."""
    from tcw.cli import collect_findings
    from tcw.findings import located
    from tcw.store.project import FsProjectRegistry
    stopped = any(KINDS["legacy"] in finding.message
                  for finding in FsProjectRegistry.open(Path(root)).check())
    out = []
    for finding in collect_findings(Path(root), work=work):
        finding = located(finding, Path(root))
        where = finding.where.rsplit(":", 1)[0] if finding.where.rsplit(":", 1)[-1] \
            .isdigit() else finding.where
        if any(_same_file(where, file, root) and KINDS.get(kind, "\0") in finding.message
               for file, kind in predicts):
            continue
        # A8 names a related project's folder, which 4.0 reports in the file
        # whose entry or search reached it.
        # The message names the folder with `/` on every system (TCW-229).
        if any(kind == "legacy" and KINDS["legacy"] in finding.message
               and (file in finding.message or path_text(file) in finding.message)
               for file, kind in predicts):
            continue
        out.append(Report("A12", finding.where, " ".join(finding.message.split())))
    return out, stopped
