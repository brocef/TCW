"""TCW-236: on Windows a file or folder with the read-only attribute cannot be
deleted, where macOS and Linux delete it, since there deleting needs write
access to the folder, not to the file. `tcw/removal.py` clears the attribute
and deletes again, and only for that reason."""

from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

import pytest

from tcw import object_folders, removal
from tcw.object_folders import remove_emptied
from tests.objectcli import obj, project, tcw  # noqa: F401

windows = pytest.mark.skipif(sys.platform != "win32",
                             reason="the read-only attribute stops a delete only on Windows")


def read_only(path: Path) -> Path:
    os.chmod(path, stat.S_IREAD)
    return path


def is_read_only(path: Path) -> bool:
    return not os.lstat(path).st_mode & stat.S_IWRITE


@windows
def test_remove_file_removes_a_read_only_file(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("x")
    removal.remove_file(read_only(f))
    assert not f.exists()


@windows
def test_remove_empty_folder_removes_a_read_only_folder(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    removal.remove_empty_folder(read_only(d))
    assert not d.exists()


@windows
def test_remove_tree_removes_read_only_files_and_folders(tmp_path):
    top = tmp_path / "top"
    (top / "sub").mkdir(parents=True)
    read_only(top / "sub")
    (top / "a.txt").write_text("a")
    read_only(top / "a.txt")
    (top / "b.txt").write_text("b")
    removal.remove_tree(top)
    assert not top.exists()


@windows
def test_a_file_held_open_keeps_its_read_only_attribute(tmp_path):
    """Refused for another reason than the attribute (open with no delete
    sharing, as Python opens a file on Windows), the file is left as it was
    found: still there, and still read-only."""
    f = tmp_path / "held.txt"
    f.write_text("x")
    read_only(f)
    with open(f):
        with pytest.raises(PermissionError):
            removal.remove_file(f)
    assert f.exists() and is_read_only(f)


@windows
def test_remove_tree_hands_what_it_cannot_remove_to_on_error(tmp_path):
    top = tmp_path / "top"
    top.mkdir()
    held = top / "held.txt"
    held.write_text("x")
    read_only(held)
    (top / "gone.txt").write_text("y")
    errors: list[BaseException] = []
    with open(held):
        removal.remove_tree(top, on_error=errors.append)
    # The held file first, then the folder it keeps from being empty.
    assert errors and isinstance(errors[0], PermissionError), errors
    assert held.exists() and is_read_only(held)
    assert not (top / "gone.txt").exists()


@windows
def test_a_link_is_never_made_writable(tmp_path):
    """`chmod` follows a link on Windows, so it would change the target. A
    link is deleted as it is, or not at all."""
    target = tmp_path / "target.txt"
    target.write_text("x")
    read_only(target)
    link = tmp_path / "link.txt"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("this system does not let the tests make a symbolic link")
    removal.remove_file(link)
    assert not os.path.lexists(link)
    assert target.exists() and is_read_only(target)


def test_off_windows_the_error_is_raised_unchanged(monkeypatch, tmp_path):
    """Off Windows a refused delete is never retried: there the read-only
    attribute is not what refused it."""
    monkeypatch.setattr(sys, "platform", "linux")
    f = tmp_path / "f.txt"
    f.write_text("x")
    error = PermissionError(13, "denied")
    with pytest.raises(PermissionError) as raised:
        removal.retry_read_only(os.unlink, str(f), error)
    assert raised.value is error
    assert f.exists()


@windows
def test_an_emptied_read_only_folder_is_removed(tmp_path):
    """`remove_emptied` removes each folder a removal left empty, a read-only
    one included."""
    store = tmp_path / "store"
    organising = store / "ns"
    organising.mkdir(parents=True)
    read_only(organising)
    assert list(remove_emptied(store, "ns/gone")) == ["ns"]
    assert not organising.exists()


@pytest.fixture
def stuck(tmp_path, monkeypatch):
    """A project whose `a/b/till` is the only term, where `a/b` can be removed
    and `a` cannot."""
    root = project(tmp_path, "shop", work={})
    obj(root, "taxonomy", "a/b/till", name="Till", kind="Vocabulary")
    real = object_folders.remove_empty_folder

    def remove(folder):
        if Path(folder).name == "a":
            raise PermissionError(13, "Permission denied", str(folder))
        real(folder)
    monkeypatch.setattr(object_folders, "remove_empty_folder", remove)
    return root


def test_each_folder_is_named_before_the_next_is_tried(stuck):
    """TCW-157: the names of those already gone were lost with the error."""
    named = []
    (stuck / "docs/taxonomy/a/b/till").rename(stuck / "elsewhere")
    with pytest.raises(PermissionError):
        for rel in remove_emptied(stuck / "docs/taxonomy", "a/b/till"):
            named.append(rel)
    assert named == ["a/b"]


def test_a_move_names_the_folder_it_removed_before_the_one_it_could_not(stuck, tcw):
    ran = tcw(["taxonomy", "move", "a/b/till", "--top"], stuck)
    assert ran.code == 0, ran
    lines = ran.err.splitlines()
    gone = lines.index("removed the empty folder docs/taxonomy/a/b/")
    assert "an empty folder it left could not be removed" in lines[gone + 1], ran


def test_a_removal_names_the_folder_it_removed_before_the_one_it_could_not(stuck, tcw):
    ran = tcw(["taxonomy", "rm", "a/b/till"], stuck)
    assert ran.code == 0 and "removed docs/taxonomy/a/b" in ran.err.splitlines(), ran


@windows
def test_an_interrupt_during_the_retry_is_never_handed_to_on_error(tmp_path, monkeypatch):
    """TCW-236 review round 1, finding 2: only an `OSError` goes to
    `on_error`. A Ctrl-C while a read-only file is made writable stops the
    removal, even one that keeps going past errors (`_remove_clone`)."""
    top = tmp_path / "top"
    top.mkdir()
    (top / "a.txt").write_text("a")
    read_only(top / "a.txt")
    real_chmod = os.chmod

    def interrupted(path, mode, *args, **kwargs):
        if mode == stat.S_IWRITE:
            raise KeyboardInterrupt
        return real_chmod(path, mode, *args, **kwargs)
    monkeypatch.setattr(os, "chmod", interrupted)
    errors: list[BaseException] = []
    with pytest.raises(KeyboardInterrupt):
        removal.remove_tree(top, on_error=errors.append)
    assert errors == []


# ── TCW-239: a file moved over a read-only one ───────────────────────────────

def write(path: Path, text: str) -> None:
    from tcw.store.fs import _atomic_write_all
    _atomic_write_all([(path, text)])


@pytest.fixture
def as_windows(monkeypatch):
    """What Windows does with the read-only attribute, on any system: a file
    that has it is neither replaced nor deleted. Returns a switch that makes
    every move fail, as one onto a file held open does."""
    monkeypatch.setattr(sys, "platform", "win32")
    real_replace, real_remove = os.replace, os.remove
    held: list[bool] = []

    def replace(source, target, **kw):
        if held or os.path.lexists(target) and is_read_only(Path(target)):
            raise PermissionError(13, "Access is denied", str(target))
        real_replace(source, target, **kw)

    def remove(path, **kw):
        if is_read_only(Path(path)):
            raise PermissionError(13, "Access is denied", str(path))
        real_remove(path, **kw)
    monkeypatch.setattr(os, "replace", replace)
    monkeypatch.setattr(os, "remove", remove)
    monkeypatch.setattr(os, "unlink", remove)
    return lambda: held.append(True)


def test_a_read_only_file_is_written_over_and_stays_read_only(tmp_path, as_windows):
    f = tmp_path / "f.md"
    f.write_text("old")
    write(read_only(f), "new")
    assert f.read_text() == "new" and is_read_only(f)
    assert os.listdir(tmp_path) == ["f.md"]


@pytest.mark.parametrize("locked", [True, False], ids=["read-only", "writable"])
def test_a_file_that_cannot_be_replaced_is_left_as_it_was(tmp_path, as_windows, locked):
    f = tmp_path / "f.md"
    f.write_text("old")
    if locked:
        read_only(f)
    mode = f.stat().st_mode
    as_windows()
    with pytest.raises(PermissionError):
        write(f, "new")
    assert f.read_text() == "old" and f.stat().st_mode == mode
    assert os.listdir(tmp_path) == ["f.md"]


def test_an_interrupt_while_replacing_leaves_the_file_read_only(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    f = tmp_path / "f.md"
    f.write_text("old")
    read_only(f)

    def replace(*names):
        raise PermissionError(13, "Access is denied") if is_read_only(f) else KeyboardInterrupt
    monkeypatch.setattr(os, "replace", replace)
    with pytest.raises(KeyboardInterrupt):
        removal.replace_file(tmp_path / "s", f)
    assert f.read_text() == "old" and is_read_only(f)


def test_a_writable_file_refused_for_another_reason_is_tried_once(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    f, source = tmp_path / "f.md", tmp_path / "s"
    f.write_text("old")
    tried = []

    def replace(*names):
        tried.append(names)
        raise PermissionError(13, "Access is denied")
    monkeypatch.setattr(os, "replace", replace)
    with pytest.raises(PermissionError):
        removal.replace_file(source, f)
    assert len(tried) == 1


def test_a_link_is_not_made_writable_to_be_replaced(tmp_path, monkeypatch):
    """`chmod` would change the file it names."""
    target, link = tmp_path / "target", tmp_path / "link"
    target.write_text("x")
    try:
        link.symlink_to(read_only(target))
    except OSError:
        pytest.skip("this system does not let the tests make a symbolic link")
    monkeypatch.setattr(sys, "platform", "win32")

    def refuse(*names):
        raise PermissionError(13, "Access is denied")
    monkeypatch.setattr(os, "replace", refuse)
    # On Windows a link can have the attribute itself; here it cannot.
    monkeypatch.setattr(os, "lstat", lambda name: os.stat_result(
        (stat.S_IFLNK | stat.S_IREAD, *[0] * 9)))
    monkeypatch.setattr(os, "chmod", lambda *a, **k: pytest.fail("a mode was changed"))
    with pytest.raises(PermissionError):
        removal.replace_file(tmp_path / "s", link)


def test_off_windows_a_refused_move_is_not_tried_again(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    f = tmp_path / "f.md"
    f.write_text("old")
    tried = []

    def replace(*names):
        tried.append(names)
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(os, "replace", replace)
    with pytest.raises(PermissionError):
        removal.replace_file(tmp_path / "s", read_only(f))
    assert len(tried) == 1 and is_read_only(f)


def test_a_record_whose_file_is_read_only_is_changed(tmp_path, tcw):
    """By the command, on the system the suite runs on: on Windows, without
    any stand-in."""
    root = project(tmp_path, "shop", work={})
    obj(root, "taxonomy", "till", name="Till", kind="Vocabulary")
    files = [p for p in (root / "docs/taxonomy/till").rglob("*") if p.is_file()]
    for f in files:
        read_only(f)
    ran = tcw(["taxonomy", "set", "till", "--label", "shelf=front"], root)
    assert ran.code == 0, ran
    assert any("shelf" in f.read_text(encoding="utf-8") for f in files)
    assert all(is_read_only(f) for f in files)
