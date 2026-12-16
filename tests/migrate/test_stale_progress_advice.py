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
    """Run the one command the advice quotes, between backticks, from the
    project folder, through this system's shell (a POSIX shell, or Command
    Prompt on Windows), exactly as the person would: the
    interpreter it names is the one tcw runs under (this test's), with no
    substitution."""
    import subprocess
    import sys
    start = line.index("`") + 1
    command = line[start:line.index("`", start)]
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


@pytest.mark.parametrize("path", ["docs/bob's notes/a b.md", "docs/a & b/c^d.md"],
                         ids=["apostrophe and space", "cmd metacharacters"])
def test_the_write_back_command_survives_an_apostrophe_and_a_space(tmp_path, path):
    """The command is quoted for the shell, so a file whose path holds an
    apostrophe and a space, or a character Command Prompt reads as an
    operator, is still written back exactly, by the interpreter tcw runs
    under (TCW-234 review round 1, finding 3)."""
    import subprocess
    record = progress.PROGRESS
    (tmp_path / record).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / record).write_text(yaml.safe_dump({"steps": [
        {"write": path, "phase": "C", "text": "one\ntwo\n"}]}))
    (tmp_path / path).parent.mkdir(parents=True)
    command = execute._write_back(path, "C", record)
    subprocess.run(command, shell=True, cwd=tmp_path, check=True)
    assert (tmp_path / path).read_bytes() == b"one\ntwo\n"


@pytest.mark.parametrize("argv, line", [
    (["C:\\py.exe", "-c", "x"], "C:\\py.exe -c x"),
    (["py", "-c", 'open("a & b")'], 'py -c "open(\\"a ^& b\\")"'),
    (["py", "a&b", "c|d"], "py a^&b c^|d"),
    (["py", "a b&c"], 'py "a b&c"'),
])
def test_command_prompt_sees_its_operators_escaped_outside_its_quotes(argv, line):
    """To cmd every `"` opens or closes a quote, `\\"` included, so the `&`
    in a quoted Python string falls outside cmd's quotes and is escaped; one
    inside cmd's quotes is left as it is."""
    assert execute.for_command_prompt(argv) == line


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
        assert "in Command Prompt (in PowerShell, with '& ' before it)" in line
        assert "POSIX shell" not in line
    else:
        assert "in a POSIX shell" in line and "Command Prompt" not in line
    assert "copy the text out" not in line
    assert "WSL" not in line
