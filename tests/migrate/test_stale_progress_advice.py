"""A file changed after `tcw migrate` stopped: the advice keeps the change
(TCW-159). What a re-run refuses and writes is unchanged; only what it, and
`tcw validate`, tell the person to do.

Each run here is stopped the way `test_migrate_execute.py` stops one
(`stop_at`), on its small 3.x tree and hand-made plan, and then a file is
edited, deleted or removed by hand before the next run.
"""

from __future__ import annotations

import shlex
import shutil
import sys
from pathlib import Path

import pytest
import yaml

from tcw.migrate import execute, progress
from tcw.migrate.model import ABSENT, Delete, Move, Plan, Write, digest
from tests.shell_support import shell_command
from tests.migrate.test_migrate_execute import (CONFIG_4, Ran, hand_plan, run,  # noqa: F401
                                                stop_at, three_x, tree)

OLD = "restore it as it was, or restore the project from version control"
WHOLE = ("first copy the whole project folder, including files version control "
         "does not track, to a place outside it")
STOP = "stop here and do not run 'tcw migrate' again"
LATER = "# later\n"


def validate(root: Path, monkeypatch, capsys) -> Ran:
    from tcw.cli import main
    monkeypatch.chdir(root)
    capsys.readouterr()
    try:
        code = main(["validate"])
    except SystemExit as stop:
        code = stop.code
    out, err = capsys.readouterr()
    return Ran(code, out, err)


def stopped(tmp_path, monkeypatch, before: int) -> Path:
    root = three_x(tmp_path / "app")
    stop_at(root, hand_plan(root), monkeypatch, stopped_before=before)
    return root


def append(root: Path, rel: str) -> None:
    with open(root / rel, "a") as handle:
        handle.write(LATER)


def b17(ran: Ran) -> str:
    """The one B17 line of a refused run, without its indent."""
    lines = [line.strip() for line in ran.err.splitlines() if line.strip().startswith("B17 ")]
    assert len(lines) == 1, ran.err
    return lines[0]


def test_ac1_a_writes_input_edited_keeps_the_edit(tmp_path, monkeypatch, run):
    root = stopped(tmp_path, monkeypatch, 4)
    append(root, "docs/capabilities/x/meta.yaml")
    before = tree(root)
    again = run(root)
    assert again.code == 3
    assert tree(root) == before
    line = b17(again)
    assert line.startswith(
        "B17 docs/capabilities/x/meta.yaml: is not as .tcw/tcw-migration-progress.yaml "
        "recorded it; docs/capabilities/x/tcw-capability.yaml was planned from it; ")
    assert OLD not in line
    for phrase in ("copy docs/capabilities/x/meta.yaml, if it still exists, outside the "
                   "project, keeping its path within the project",
                   "keep every copy until the migration and your re-applied changes are "
                   "finished",
                   "as it was before 'tcw migrate' first ran",
                   STOP,
                   "not by copying your kept copy over it",
                   "would lose every change made since the run stopped"):
        assert phrase in line, phrase


def test_ac2_a_file_the_run_created_edited_then_the_advice_followed(tmp_path,
                                                                    monkeypatch, run):
    root = stopped(tmp_path, monkeypatch, 7)
    append(root, ".tcw/tcw-config.yaml")
    before = tree(root)
    again = run(root)
    assert again.code == 3
    assert tree(root) == before
    line = b17(again)
    assert OLD not in line
    assert ".tcw/tcw-config.yaml did not exist before the run" in line
    assert "then remove .tcw/tcw-config.yaml from the project" in line
    # Followed word for word: copied out keeping its path, removed, run again.
    kept = tmp_path / "kept" / ".tcw/tcw-config.yaml"
    kept.parent.mkdir(parents=True)
    shutil.copy2(root / ".tcw/tcw-config.yaml", kept)
    (root / ".tcw/tcw-config.yaml").unlink()
    done = run(root)
    assert done.code == 0, done.err
    assert not (root / progress.PROGRESS).exists()
    assert (root / ".tcw/tcw-config.yaml").read_text() == CONFIG_4
    assert kept.read_text().endswith(LATER)


def test_ac3_a_moved_file_edited_is_the_moved_advice(tmp_path, monkeypatch, run):
    root = stopped(tmp_path, monkeypatch, 4)
    append(root, "docs/capabilities/auth/description.md")
    again = run(root)
    assert again.code == 3
    line = b17(again)
    assert "docs/capabilities/auth changed after the run moved docs/capabilities/ov " \
           "there" in line
    assert "put the files in docs/capabilities/auth back as they were in " \
           "docs/capabilities/ov before the run" in line
    assert "copy docs/capabilities/auth, if it still exists" in line
    assert OLD not in line


def test_ac4_a_deletions_own_file_edited_is_before(tmp_path, monkeypatch, run):
    root = stopped(tmp_path, monkeypatch, 5)
    append(root, "docs/capabilities/x/meta.yaml")
    again = run(root)
    assert again.code == 3
    line = b17(again)
    assert "as it was before 'tcw migrate' first ran" in line
    assert OLD not in line
    assert (root / "docs/capabilities/x/meta.yaml").read_text().endswith(LATER)


def test_ac5_a_move_with_both_places_present_is_the_last_resort(tmp_path):
    (tmp_path / "a").write_text("one\n", newline="")
    (tmp_path / "b").write_text("two\n", newline="")
    step = Move("a", "b", "B", (("", digest("one\n")),))
    assert execute._where(step, tmp_path) == (execute.CHANGED, "a")
    fix = execute.advice(step, "a", tmp_path, [step])
    assert WHOLE in fix
    assert fix.index(WHOLE) < fix.index("restore the project")
    assert "stop here" in fix


def test_ac6_validate_repeats_migrates_advice(tmp_path, monkeypatch, capsys, run):
    root = stopped(tmp_path, monkeypatch, 7)
    append(root, ".tcw/tcw-config.yaml")
    refused = run(root)
    checked = validate(root, monkeypatch, capsys)
    assert checked.code == 1
    start = (f"error: {progress.PROGRESS}: an unfinished 'tcw migrate' whose progress "
             f"record does not match the project: ")
    lines = [line.strip() for line in (checked.out + checked.err).splitlines()
             if line.strip().startswith(start)]
    assert len(lines) == 1, checked.out + checked.err
    assert lines[0] == start + b17(refused)[len("B17 "):]
    assert ".tcw/tcw-config.yaml" in lines[0]
    assert "run 'tcw migrate' again in this project to finish it" \
        not in checked.out + checked.err


def test_ac7_nothing_edited_is_said_as_before(tmp_path, monkeypatch, capsys, run):
    root = stopped(tmp_path, monkeypatch, 7)
    checked = validate(root, monkeypatch, capsys)
    assert checked.code == 1
    assert (f"error: {progress.PROGRESS}: an unfinished 'tcw migrate': run 'tcw migrate' "
            f"again in this project to finish it") in checked.out + checked.err
    assert "does not match the project" not in checked.out + checked.err
    assert run(root).code == 0


def test_ac9_a_dry_run_says_the_same(tmp_path, monkeypatch, run):
    root = stopped(tmp_path, monkeypatch, 7)
    append(root, ".tcw/tcw-config.yaml")
    dry = run(root, dry_run=True)
    assert dry.code == 3
    assert b17(dry) == b17(run(root))


def test_ac10_an_unreadable_record_copies_the_whole_folder_first(tmp_path, run):
    plan = hand_plan(three_x(tmp_path))
    data = yaml.safe_load(progress.dump(plan))
    del data["project"]
    (tmp_path / ".tcw").mkdir()
    (tmp_path / progress.PROGRESS).write_text(yaml.safe_dump(data), newline="")
    refused = run(tmp_path)
    assert refused.code == 3
    line = b17(refused)
    assert WHOLE in line
    assert line.index(WHOLE) < line.index("restore the project from version control")
    assert "stop here" in line


def test_ac13_copies_keep_their_path(tmp_path, run):
    caps = "docs/capabilities"
    for name in ("a", "b"):
        (tmp_path / caps / name).mkdir(parents=True)
        (tmp_path / caps / name / "meta.yaml").write_text(f"name: {name}\n", newline="")
    steps = [Write(f"{caps}/{name}/tcw-capability.yaml", "C", ABSENT, f"id: {name}\n",
                   ("C9",), ((f"{caps}/{name}/meta.yaml", digest(f"name: {name}\n")),))
             for name in ("a", "b")]
    (tmp_path / ".tcw").mkdir()
    (tmp_path / progress.PROGRESS).write_text(
        progress.dump(Plan("app", "filesystem", steps=steps)), newline="")
    for name in ("a", "b"):
        meta = tmp_path / caps / name / "meta.yaml"
        meta.write_text(f"name: {name}\n" + LATER, newline="")
        line = b17(run(tmp_path))
        assert (f"copy {caps}/{name}/meta.yaml, if it still exists, outside the project, "
                f"keeping its path within the project") in line
        assert "keep every copy until the migration and your re-applied changes are " \
               "finished" in line
        meta.write_text(f"name: {name}\n", newline="")


def test_ac14_a_file_deleted_after_the_stop(tmp_path, monkeypatch, run):
    root = stopped(tmp_path, monkeypatch, 4)
    (root / "docs/capabilities/x/meta.yaml").unlink()
    before = tree(root)
    again = run(root)
    assert again.code == 3
    assert tree(root) == before
    line = b17(again)
    for phrase in ("as it was before 'tcw migrate' first ran",
                   "if it still exists",
                   "if you deleted docs/capabilities/x/meta.yaml, note that you did",
                   "if your change was deleting a file, delete the file the migration "
                   "made from it"):
        assert phrase in line, phrase


def test_ac15_a_move_with_both_places_gone_is_before(tmp_path, monkeypatch, run):
    root = stopped(tmp_path, monkeypatch, 4)            # ov already moved to auth
    shutil.rmtree(root / "docs/capabilities/auth")
    line = b17(run(root))
    assert line.startswith("B17 docs/capabilities/ov: ")
    assert "copy docs/capabilities/ov, if it still exists" in line
    assert "as it was before 'tcw migrate' first ran" in line
    assert "whole project folder" not in line
    # Followed: the old place put back as it was before the run.
    three_x(tmp_path / "fresh")
    shutil.copytree(tmp_path / "fresh/docs/capabilities/ov", root / "docs/capabilities/ov")
    done = run(root)
    assert done.code == 0, done.err
    assert not (root / progress.PROGRESS).exists()
    assert sorted(p.name for p in (root / "docs/capabilities/auth").iterdir()) == \
        ["description.md", "meta.yaml"]


def gitignore_record(root: Path, first_phase: str) -> None:
    """Two writes of one file, the first with nothing before it, as
    `tcw/migrate/config.py`'s `plan_ignore` plans `.tcw/.gitignore`; the first
    done, the run stopped before the second."""
    steps = [Write(".tcw/.gitignore", first_phase, ABSENT, "one\n", ("C1",)),
             Write(".tcw/.gitignore", "D", digest("one\n"), "one\ntwo\n", ("C1",))]
    (root / ".tcw").mkdir()
    (root / progress.PROGRESS).write_text(
        progress.dump(Plan("app", "filesystem", steps=steps)), newline="")
    (root / ".tcw/.gitignore").write_text("one\n" + LATER, newline="")


def test_ac16_a_file_written_twice_its_first_write_walked_again_is_new(tmp_path, run):
    """The first write is one a re-run walks: the advice is **new**, decided by
    the first step that touches the path, and following it finishes."""
    gitignore_record(tmp_path, "C")
    line = b17(run(tmp_path))
    assert ".tcw/.gitignore did not exist before the run" in line
    (tmp_path / ".tcw/.gitignore").unlink()
    done = run(tmp_path)
    assert done.code == 0, done.err
    assert (tmp_path / ".tcw/.gitignore").read_text() == "one\ntwo\n"


def test_ac16_a_file_first_written_in_phase_a_is_put_back_as_the_run_wrote_it(tmp_path,
                                                                             run):
    """Phase A is not walked again, so neither "remove it" (new) nor "as it was
    before the run" (before) lets the re-run go on: the record accepts the
    file only as phase A wrote it, and the record holds that text."""
    gitignore_record(tmp_path, "A")
    line = b17(run(tmp_path))
    assert "did not exist before the run" not in line
    assert "as it was before 'tcw migrate' first ran" not in line
    assert "put .tcw/.gitignore back exactly as the run wrote it" in line
    assert "copy .tcw/.gitignore, if it still exists" in line
    # Followed: the text the record holds for that write put back.
    record = progress.load(tmp_path)
    first = next(s for s in record.steps if s.phase == "A" and s.path == ".tcw/.gitignore")
    (tmp_path / ".tcw/.gitignore").write_text(first.text, newline="")
    done = run(tmp_path)
    assert done.code == 0, done.err
    assert (tmp_path / ".tcw/.gitignore").read_text() == "one\ntwo\n"


def test_a_deletions_waited_for_file_nothing_writes_is_the_last_resort(tmp_path):
    (tmp_path / "meta.yaml").write_text("m\n", newline="")
    (tmp_path / "state.yaml").write_text("changed\n", newline="")
    step = Delete("meta.yaml", "C", digest("m\n"), "state.yaml", digest("s\n"))
    assert execute._where(step, tmp_path) == (execute.CHANGED, "state.yaml")
    fix = execute.advice(step, "state.yaml", tmp_path, [step])
    assert WHOLE in fix and "stop here" in fix


def test_ac12_the_old_advice_is_gone_from_the_code():
    """The old advice text is gone from the code (AC 12)."""
    code = Path(execute.__file__).parent
    for path in [*code.glob("*.py"), code.parent / "validate.py"]:
        assert "restore it as it was" not in path.read_text(), path


# ---------------------------------------------------------------------------
# Review round 1 (TCW-159 implement round 2)

FORMAT = "that copy is in the old format"


def written_back(line: str, root: Path) -> None:
    """Run the first command the advice quotes, between backticks, from the
    project folder, through this system's shell (a POSIX shell, or Command
    Prompt on Windows, typed at its prompt), exactly as the person would: the
    interpreter it names is the one tcw runs under (this test's), with no
    substitution."""
    import subprocess
    import sys
    start = line.index("`") + 1
    command = line[start:line.index("`", start)]
    if sys.platform == "win32":
        # The first of the two is for Command Prompt; both are run, each in
        # its own shell, by `test_the_write_back_commands_write_the_file_exactly`.
        assert command.startswith(execute.for_command_prompt([sys.executable, "-c"])), command
        typed_in("cmd", command, root)
        return
    assert command.startswith(shell_command(sys.executable) + " -c "), command
    subprocess.run(command, shell=True, cwd=root, check=True)


def test_a_converted_file_edited_after_its_input_was_deleted_is_written(tmp_path,
                                                                       monkeypatch, run):
    """The usual phase C pair: the run wrote tcw-capability.yaml, then deleted
    its 3.x meta.yaml, and stopped; the person edits the written file. Putting
    it back as the run wrote it is the one thing a re-run accepts (removing it
    would be refused again at the deleted meta.yaml)."""
    root = stopped(tmp_path, monkeypatch, 6)
    state = "docs/capabilities/x/tcw-capability.yaml"
    assert not (root / "docs/capabilities/x/meta.yaml").exists()
    append(root, state)
    before = tree(root)
    again = run(root)
    assert again.code == 3
    assert tree(root) == before
    line = b17(again)
    assert line.startswith(f"B17 {state}: ")
    assert "did not exist before the run" not in line
    assert f"put {state} back exactly as the run wrote it" in line
    assert f"whose 'write' is {state} and whose 'phase' is C" in line
    assert FORMAT not in line
    # Followed word for word: copied out keeping its path, written back with
    # the command the advice gives, run again, the change re-applied.
    kept = tmp_path / "kept" / state
    kept.parent.mkdir(parents=True)
    shutil.copy2(root / state, kept)
    written_back(line, root)
    done = run(root)
    assert done.code == 0, done.err
    assert not (root / progress.PROGRESS).exists()
    assert kept.read_text().endswith(LATER)
    with open(root / state, "a") as handle:
        handle.write(LATER)
    assert (root / state).read_text() == kept.read_text()


def test_the_phase_a_write_back_command_works_too(tmp_path, run):
    gitignore_record(tmp_path, "A")
    line = b17(run(tmp_path))
    written_back(line, tmp_path)
    done = run(tmp_path)
    assert done.code == 0, done.err
    assert (tmp_path / ".tcw/.gitignore").read_text() == "one\ntwo\n"


def test_only_the_before_advice_says_the_kept_copy_is_old_format(tmp_path,
                                                                monkeypatch, run):
    root = stopped(tmp_path, monkeypatch, 4)
    append(root, "docs/capabilities/x/meta.yaml")
    assert FORMAT in b17(run(root))                       # before
    other = stopped(tmp_path / "moved", monkeypatch, 4)
    append(other, "docs/capabilities/auth/description.md")
    assert FORMAT not in b17(run(other))                  # moved
    new = stopped(tmp_path / "new", monkeypatch, 7)
    append(new, ".tcw/tcw-config.yaml")
    assert FORMAT not in b17(run(new))                    # new


def test_a_move_with_both_places_gone_names_the_new_place_too(tmp_path, monkeypatch,
                                                              run):
    root = stopped(tmp_path, monkeypatch, 4)
    shutil.rmtree(root / "docs/capabilities/auth")
    line = b17(run(root))
    assert "docs/capabilities/auth, where the run moves docs/capabilities/ov, " \
           "does not exist either" in line
    assert "if your change was deleting it, delete docs/capabilities/auth" in line


def test_none_says_digests_of_the_files_the_run_read(tmp_path, monkeypatch, run):
    root = stopped(tmp_path, monkeypatch, 4)
    append(root, "docs/capabilities/x/meta.yaml")
    line = b17(run(root))
    assert "holds only digests of the files the run read, not their contents" in line


def test_a_move_not_yet_made_does_not_say_the_new_place_is_gone(tmp_path,
                                                                 monkeypatch, run):
    """TCW-159 review round 2: the run stopped before moving ov to auth, and
    the person edited ov. auth is missing only because the run never made
    it, so the advice must not say it is gone or tell the person to delete
    it again."""
    root = stopped(tmp_path, monkeypatch, 2)
    assert not (root / "docs/capabilities/auth").exists()
    append(root, "docs/capabilities/ov/description.md")
    line = b17(run(root))
    assert "as it was before 'tcw migrate' first ran" in line
    assert "does not exist either" not in line
    assert "delete docs/capabilities/auth" not in line


WRITE_BACK_PATHS = ["docs/plain/x.md", "docs/a & b/c^d.md", "docs/bob's notes/a b.md",
                    "docs/%USERNAME%/x.md", "docs/$HOME/x.md", "docs/50% (off) [x]/y;z.md",
                    "docs/O\u2019Brien \u00e9t\u00e9 \U0001f600/x.md"]
windows = pytest.mark.skipif(sys.platform != "win32", reason="Command Prompt and "
                             "PowerShell are Windows' shells")


def typed_in(shell: str, line: str, cwd: Path) -> str:
    """What `shell` prints when `line` is typed at its prompt, as a person
    pastes the advice: `cmd` and Windows PowerShell 5.1 read it from
    standard input, as they would from the keyboard, not as a `/c`
    argument, which it reads by other rules. Windows PowerShell 5.1 reads it
    from a UTF-8 script outside `cwd`, which its tokenizer reads as it reads
    a typed line, and which carries any character, where standard input
    carries only the console's code page."""
    import os
    import subprocess
    import tempfile
    system = Path(os.environ["SystemRoot"], "System32")
    if shell == "cmd":
        done = subprocess.run([str(system / "cmd.exe"), "/d", "/q"],
                              input=line + "\r\nexit\r\n", cwd=cwd, capture_output=True,
                              text=True, timeout=60)
        return done.stdout + done.stderr
    with tempfile.TemporaryDirectory() as folder:
        script = Path(folder, "typed.ps1")
        script.write_text(line + "\r\n", encoding="utf-8-sig")
        done = subprocess.run([str(system / "WindowsPowerShell/v1.0/powershell.exe"),
                               "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                               "-File", str(script)], cwd=cwd, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=60)
    return done.stdout + done.stderr


def one_record(root: Path, path: str) -> str:
    record = progress.PROGRESS
    (root / record).parent.mkdir(parents=True, exist_ok=True)
    (root / record).write_text(yaml.safe_dump({"steps": [
        {"write": path, "phase": "C", "text": "one\ntwo\n"}]}))
    (root / path).parent.mkdir(parents=True)
    return record


def files(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


@pytest.mark.parametrize("path", WRITE_BACK_PATHS)
def test_the_write_back_commands_write_the_file_exactly(tmp_path, path):
    """Each command the advice gives is run as printed, in the shell it names,
    and writes the file back byte for byte and nothing else, whatever the
    path holds: a space, an apostrophe, an operator of either shell, or a
    `%name%` cmd would expand (TCW-234 review round 1, finding 3; TCW-235)."""
    import subprocess
    commands = execute._write_back(path, "C", progress.PROGRESS)
    if sys.platform != "win32":
        [(where, command)] = commands
        record = one_record(tmp_path, path)
        subprocess.run(command, shell=True, cwd=tmp_path, check=True)
        assert (tmp_path / path).read_bytes() == b"one\ntwo\n"
        return
    assert [where for where, _ in commands] == ["in Command Prompt", "in PowerShell"]
    for where, command in commands:
        root = tmp_path / where.split()[-1]
        root.mkdir()
        record = one_record(root, path)
        printed = typed_in("cmd" if where == "in Command Prompt" else "powershell",
                           command, root)
        assert (root / path).exists(), (where, command, printed)
        assert (root / path).read_bytes() == b"one\ntwo\n", (where, printed)
        assert files(root) == sorted([record, path]), (where, printed)


@pytest.mark.parametrize("path", WRITE_BACK_PATHS)
def test_the_posix_program_writes_the_file_exactly_on_any_system(tmp_path, monkeypatch, path):
    """TCW-244: the macOS and Linux advice's program, handed over as a POSIX
    shell would hand it (`shlex.split`), run on whatever system runs the
    suite. Its literals came from `json.dumps`, whose surrogate pair for a
    character outside the BMP Python reads as two characters, so the record
    was never found."""
    import json
    import shlex
    import subprocess
    monkeypatch.setattr(execute.os, "name", "posix")
    [(where, command)] = execute._write_back(path, "C", progress.PROGRESS)
    monkeypatch.undo()
    assert where == execute.POSIX_SHELL
    one_record(tmp_path, path)
    done = subprocess.run(shlex.split(command), cwd=tmp_path, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    assert done.returncode == 0, done.stderr
    assert (tmp_path / path).read_bytes() == b"one\ntwo\n"
    if all(ord(ch) < 0x10000 for ch in path):
        program = shlex.split(command)[2]
        assert json.dumps(path) in program, "a path that worked before is printed as before"


@pytest.mark.parametrize("value", ["docs/O\u2019Brien \u00e9t\u00e9/x.md", "\u2028\u2029\uffff",
                                   "\u4e2d\u6587 \u0436", "\ud800 lone", "a\"b\\\\c\x01\x7f"])
def test_the_posix_literal_is_json_for_any_text_inside_the_bmp(value):
    """TCW-244 review round 1, finding 1: every `WRITE_BACK_PATHS` path inside
    the BMP is ASCII, so the promise that such a path prints as before is
    pinned here for text that is not."""
    import ast
    import json
    assert execute._json_text(value) == json.dumps(value)
    assert ast.literal_eval(execute._json_text(value)) == value


def test_the_posix_literal_reads_back_a_character_outside_the_bmp():
    import ast
    value = "x \U0001f600 \U00010000 \U0010ffff"
    literal = execute._json_text(value)
    assert literal.isascii()
    assert ast.literal_eval(literal) == value


ARGUMENTS = ["plain", "a b", "a & b", "c ^ d", "x|y<z>w", "%USERNAME% x", "%NOSUCHVAR%",
             "100%", "%%", "$HOME `x", "it's", "50% (off) [x], y;z", "!x!", "C:\\a\\%x%\\b",
             "back\\slash \\\\ two"]
SHOW = "import sys, json; print('<<' + json.dumps(sys.argv[1:]) + '>>')"


def passed(shell: str, argv: list[str], cwd: Path) -> list[str]:
    import json
    quote = execute.for_command_prompt if shell == "cmd" else execute.for_powershell
    printed = typed_in(shell, quote(argv), cwd)
    assert "<<" in printed, printed
    return json.loads(printed[printed.rindex("<<") + 2:printed.rindex(">>")])


@windows
@pytest.mark.parametrize("shell", ["cmd", "powershell"])
@pytest.mark.parametrize("argument", ARGUMENTS)
def test_each_shell_passes_every_argument_unchanged(tmp_path, shell, argument):
    assert passed(shell, [sys.executable, "-c", SHOW, argument], tmp_path) == [argument]


@windows
@pytest.mark.parametrize("argument", ["O\u2019Brien", "a\u2018b\u201ac\u201bd", "it's \u2019 '",
                                      "\u00e9t\u00e9 \U0001f600"])
def test_powershell_passes_every_single_quote_unchanged(tmp_path, argument):
    """PowerShell reads `‘ ’ ‚ ‛` as single quotes too, so each is doubled
    like `'` (TCW-235 review round 1, finding 1)."""
    assert passed("powershell", [sys.executable, "-c", SHOW, argument], tmp_path) == [argument]


@pytest.mark.parametrize("value", ["plain", "a\\b", "it's", "O\u2019Brien", "\u00e9t\u00e9",
                                   "\U0001f600", "\udc80 lone", "tab\tnew\nline", "\x7f\x80"])
def test_the_program_s_strings_are_printable_ascii_and_read_back_exactly(value):
    """No shell's code page and no quote character of PowerShell's can
    change the program: its strings are printable ASCII, with no `"`, and
    read back as the text they stand for, a lone surrogate included (TCW-235
    review round 1, finding 3)."""
    import ast
    literal = execute._python_text(value)
    assert literal.isascii() and literal.isprintable() and '"' not in literal, ascii(literal)
    assert ast.literal_eval(literal) == value


@windows
@pytest.mark.parametrize("argument", ["ends with \\", "ends with two \\\\", "a b\\", "x\\"])
def test_command_prompt_passes_a_trailing_backslash_unchanged(tmp_path, argument):
    """The `\\` before the quote the quoting adds is doubled, so the C runtime
    does not read `\\"` as a quote in the text."""
    assert passed("cmd", [sys.executable, "-c", SHOW, argument], tmp_path) == [argument]


@pytest.mark.parametrize("argument", ['say "hi"'])
def test_command_prompt_refuses_a_double_quote(argument):
    with pytest.raises(ValueError):
        execute.for_command_prompt(["py", argument])


@pytest.mark.parametrize("argument", ['say "hi"', "a b\\", "", "x\\"])
def test_powershell_refuses_what_windows_powershell_would_change(argument):
    """Windows PowerShell 5.1 passes `'a b\\'` as `a b"`, drops `''`, and
    mangles a `"`. None of the write-back's arguments has any of these."""
    with pytest.raises(ValueError):
        execute.for_powershell(["py", argument])


@pytest.mark.parametrize("argv, line", [
    (["C:\\py.exe", "-c", "x"], '"C:\\py.exe" "-c" "x"'),
    (["py", "a & b"], '"py" "a & b"'),
    (["py", "%USERNAME%"], '"py" ""%"USERNAME"%""'),
    (["py", "C:\\a\\"], '"py" "C:\\a\\\\"'),
    (["py", "a\\%b"], '"py" "a\\\\"%"b"'),
])
def test_command_prompt_quotes_every_argument(argv, line):
    """Every argument in `"…"`, so no operator of cmd's is outside a quote;
    a `%` outside them, so that the name between two is quoted, and no
    variable's; and a
    `\\` before a quote the quoting adds doubled."""
    assert execute.for_command_prompt(argv) == line


def test_powershell_runs_every_argument_single_quoted():
    assert execute.for_powershell(["C:\\py.exe", "-c", "it's $x"]) == \
        "& 'C:\\py.exe' '-c' 'it''s $x'"


def test_off_windows_the_advice_is_unchanged(monkeypatch):
    """The POSIX command and its advice are byte for byte what they were
    before TCW-235, captured from that code."""
    import os
    monkeypatch.setattr(os, "name", "posix")
    monkeypatch.setattr(sys, "executable", "/usr/bin/python3")
    command = ("/usr/bin/python3 -c 'import yaml; s = next(s for s in yaml.safe_load(open("
               "\".tcw/r.yaml\", encoding=\"utf-8\"))[\"steps\"] if s.get(\"write\") == "
               "\"docs/a b.md\" and s[\"phase\"] == \"C\"); open(\"docs/a b.md\", \"w\", "
               "encoding=\"utf-8\", newline=\"\").write(s[\"text\"])'")
    assert execute._write_back("docs/a b.md", "C", ".tcw/r.yaml") == \
        [("in a POSIX shell", command)]
    assert ("is C, and, run from the project folder in a POSIX shell, `" + command
            + "` writes it back; run 'tcw migrate' again;") \
        in execute._written("docs/a b.md", "C", ".tcw/r.yaml")


def test_an_old_place_deleted_before_the_move_is_described_truly(tmp_path,
                                                                 monkeypatch, run):
    """TCW-159 review round 3: stopped before moving ov to auth, the person
    deleted ov. The record cannot tell this from "moved, then auth deleted",
    so the advice must not claim the run moved anything."""
    root = stopped(tmp_path, monkeypatch, 2)
    shutil.rmtree(root / "docs/capabilities/ov")
    line = b17(run(root))
    assert "where the run moves docs/capabilities/ov, does not exist either" in line
    assert "had moved" not in line and "again" not in line.split("does not exist")[1]


def test_the_advice_names_the_shell_its_command_is_quoted_for(tmp_path, monkeypatch, run):
    """TCW-159 review round 3 told Windows to copy the text by hand, since the
    command was quoted for a POSIX shell; it is now quoted for Command Prompt
    there (TCW-234), and the advice names the shell it is for. It never
    names WSL, whose shell cannot run a native interpreter's path."""
    root = stopped(tmp_path, monkeypatch, 6)
    append(root, "docs/capabilities/x/tcw-capability.yaml")
    line = b17(run(root))
    if sys.platform == "win32":
        assert "in Command Prompt, `\"" in line
        assert "`, or in PowerShell, `& '" in line
        assert "with '& ' before it" not in line
        assert "POSIX shell" not in line
    else:
        assert "in a POSIX shell" in line and "Command Prompt" not in line
    assert "copy the text out" not in line
    assert "WSL" not in line
