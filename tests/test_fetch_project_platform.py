"""How `fetch_project` holds the target's parent on each platform (TCW-230).

On POSIX the parent is a directory descriptor and the folder is reached
through it; on Windows, which has none, it is a handle that pins the folder's
path, and the folder is reached by path. The Windows tests run only there;
the POSIX test only off it.
"""

from __future__ import annotations

import os
import stat
import subprocess
import sys

import pytest

from tcw.provision import _folder_state
from tcw.store import fs
from tcw.store.fs import (FetchRefused, _hold_folder, _plain_path, _remove_clone,
                          _rename_in, fetch_project)
from tests.provision_support import make_remote, project_files

windows = pytest.mark.skipif(sys.platform != "win32", reason="the Windows pin")
posix = pytest.mark.skipif(sys.platform == "win32", reason="directory descriptors")


@windows
def test_a_held_folder_and_every_folder_above_it_cannot_be_renamed(tmp_path):
    above = tmp_path / "above"
    held = above / "held"
    held.mkdir(parents=True)
    fd = _hold_folder(held)
    try:
        for folder in (held, above):
            with pytest.raises(OSError):
                os.rename(folder, folder.with_name(folder.name + "-moved"))
        with pytest.raises(OSError):
            os.rmdir(held)
        same = os.fstat(fd)
        now = os.stat(held)
        assert (same.st_dev, same.st_ino) == (now.st_dev, now.st_ino)
    finally:
        os.close(fd)
    os.rename(above, tmp_path / "above-moved")
    assert (tmp_path / "above-moved" / "held").is_dir()


@windows
def test_a_folder_that_cannot_be_held_is_an_os_error_naming_it(tmp_path):
    with pytest.raises(OSError) as raised:
        _hold_folder(tmp_path / "absent")
    assert raised.value.filename == str(tmp_path / "absent")
    assert raised.value.winerror == 2


@windows
def test_a_rename_in_a_held_folder_replaces_only_an_empty_folder(tmp_path):
    (tmp_path / "from").mkdir()
    (tmp_path / "empty").mkdir()
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "f").write_text("kept\n", encoding="utf-8")
    fd = _hold_folder(tmp_path)
    try:
        with pytest.raises(OSError):
            _rename_in(tmp_path, fd, "from", "full")
        _rename_in(tmp_path, fd, "from", "empty")
    finally:
        os.close(fd)
    assert not (tmp_path / "from").exists()
    assert (tmp_path / "empty").is_dir()
    assert (tmp_path / "full" / "f").read_text(encoding="utf-8") == "kept\n"


@windows
def test_a_rename_in_replaces_an_empty_read_only_folder(tmp_path):
    """TCW-236 review round 2, finding 1: POSIX `rename` replaces an empty
    folder whatever its mode, so on Windows the read-only attribute does not
    keep the fetched clone from taking its place."""
    (tmp_path / "from").mkdir()
    (tmp_path / "from" / "f").write_text("moved\n", encoding="utf-8")
    (tmp_path / "empty").mkdir()
    os.chmod(tmp_path / "empty", stat.S_IREAD)
    fd = _hold_folder(tmp_path)
    try:
        _rename_in(tmp_path, fd, "from", "empty")
    finally:
        os.close(fd)
    assert not (tmp_path / "from").exists()
    assert (tmp_path / "empty" / "f").read_text(encoding="utf-8") == "moved\n"


@windows
def test_a_fetch_into_an_empty_folder_replaces_it(tmp_path):
    remote = make_remote(tmp_path, "core", project_files("core"))
    target = tmp_path / "core"
    target.mkdir()
    fetch_project(str(remote), None, target, project_id="core")
    assert (target / ".tcw" / "tcw-config.yaml").is_file()
    assert sorted(tmp_path.glob(".tcw-staging-*")) == []


def test_a_clone_with_read_only_files_is_removed(tmp_path):
    clone = tmp_path / "clone"
    (clone / "objects").mkdir(parents=True)
    pack = clone / "objects" / "pack.idx"
    pack.write_text("x", encoding="utf-8")
    pack.chmod(stat.S_IREAD)
    _remove_clone(clone)
    assert not clone.exists()


@posix
def test_posix_reaches_the_folder_through_its_descriptor(tmp_path, monkeypatch):
    """Off Windows, the three calls are the ones made before TCW-230."""
    remote = make_remote(tmp_path, "core", project_files("core"))
    calls = []
    real_open, real_mkdir, real_rename = os.open, os.mkdir, os.rename

    def recording_open(path, flags, *args, **kwargs):
        fd = real_open(path, flags, *args, **kwargs)
        calls.append(("open", flags, fd))
        return fd

    def recording_mkdir(path, *args, **kwargs):
        calls.append(("mkdir", kwargs.get("dir_fd")))
        return real_mkdir(path, *args, **kwargs)

    def recording_rename(source, target, **kwargs):
        calls.append(("rename", kwargs.get("src_dir_fd"), kwargs.get("dst_dir_fd")))
        return real_rename(source, target, **kwargs)

    monkeypatch.setattr(fs.os, "open", recording_open)
    monkeypatch.setattr(fs.os, "mkdir", recording_mkdir)
    monkeypatch.setattr(fs.os, "rename", recording_rename)
    fetch_project(str(remote), None, tmp_path / "core", project_id="core")
    monkeypatch.undo()

    held = [fd for kind, flags, fd in (c for c in calls if c[0] == "open")
            if flags & os.O_DIRECTORY]
    assert len(held) == 1, calls
    assert ("mkdir", held[0]) in calls
    assert ("rename", held[0], held[0]) in calls


def _junction(link, target):
    """A junction, which Windows lets anyone make, unlike a symbolic link."""
    subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True,
                   capture_output=True, stdin=subprocess.DEVNULL)


@windows
def test_a_parent_that_is_a_file_is_refused_as_not_a_folder(tmp_path):
    remote = make_remote(tmp_path, "core", project_files("core"))
    (tmp_path / "notes.txt").write_text("mine\n", encoding="utf-8")
    with pytest.raises(FetchRefused, match=r"cannot open .*notes\.txt: Not a directory"):
        fetch_project(str(remote), None, tmp_path / "notes.txt" / "core", project_id="core")
    assert (tmp_path / "notes.txt").read_text(encoding="utf-8") == "mine\n"


@windows
def test_a_junction_at_the_target_is_refused_as_a_link_is(tmp_path):
    remote = make_remote(tmp_path, "core", project_files("core"))
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    _junction(tmp_path / "core", elsewhere)
    with pytest.raises(FetchRefused, match="is not empty"):
        fetch_project(str(remote), None, tmp_path / "core", project_id="core")
    assert os.lstat(tmp_path / "core").st_reparse_tag
    assert list(elsewhere.iterdir()) == []
    assert _folder_state(tmp_path / "core") == "occupied"


@windows
def test_a_parent_reached_through_a_junction_is_not_held(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    _junction(tmp_path / "via", real)
    with pytest.raises(OSError, match="it leads to"):
        _hold_folder(tmp_path / "via")


@windows
def test_a_folder_below_a_file_is_occupied_as_on_posix(tmp_path):
    (tmp_path / "notes.txt").write_text("mine\n", encoding="utf-8")
    assert _folder_state(tmp_path / "notes.txt" / "core") == "occupied"
    assert _folder_state(tmp_path / "absent" / "core") == "absent"


@windows
def test_a_failed_move_puts_the_empty_folder_back(tmp_path, monkeypatch):
    (tmp_path / "from").mkdir()
    (tmp_path / "empty").mkdir()
    real_rename = os.rename

    def failing(source, target, *args, **kwargs):
        raise PermissionError(13, "Access is denied")
    fd = _hold_folder(tmp_path)
    monkeypatch.setattr(fs.os, "rename", failing)
    try:
        with pytest.raises(PermissionError):
            _rename_in(tmp_path, fd, "from", "empty")
    finally:
        monkeypatch.setattr(fs.os, "rename", real_rename)
        os.close(fd)
    assert (tmp_path / "empty").is_dir() and (tmp_path / "from").is_dir()


def test_the_final_path_loses_only_its_long_path_prefix():
    """Review round 1, finding 6: what `GetFinalPathNameByHandleW` gives back
    compares with the path asked for, a share's as a drive's."""
    assert _plain_path("\\\\?\\UNC\\server\\share\\x") == "\\\\server\\share\\x"
    assert _plain_path("\\\\?\\C:\\x") == "C:\\x"
    assert _plain_path("C:\\x") == "C:\\x"


@posix
def test_posix_cleanup_after_a_failure_is_rmtree_ignoring_errors(tmp_path, monkeypatch):
    """Review round 1, finding 3: a failed store checkout's cleanup removes
    what it can, as it did before TCW-230."""
    calls = []
    monkeypatch.setattr(fs.shutil, "rmtree", lambda *a, **k: calls.append((a, k)))
    _remove_clone(tmp_path / "staging", keep_going=True)
    assert calls == [((tmp_path / "staging",), {"ignore_errors": True})]


@windows
def test_a_cleanup_after_a_failure_removes_what_it_can(tmp_path):
    """Review round 1, finding 3, on Windows: a file held open by another
    program is left, and everything else is removed, even what is reached
    after it: `rmtree` visits `a` before `objects` (review round 2, finding
    1), so a cleanup that stopped at the first failure would leave `loose`."""
    clone = tmp_path / "staging"
    (clone / "objects").mkdir(parents=True)
    (clone / "a").mkdir()
    loose = clone / "objects" / "loose"
    loose.write_text("x")
    os.chmod(loose, stat.S_IREAD)
    held = clone / "a" / "held"
    with open(held, "w") as busy:
        busy.write("x")
        busy.flush()
        _remove_clone(clone, keep_going=True)
        assert not loose.exists()
        assert held.exists()
    with pytest.raises(PermissionError):
        with open(held, "w"):
            _remove_clone(clone)


@windows
def test_a_failed_rename_in_puts_back_a_read_only_folder_as_it_was(tmp_path):
    """TCW-236 review round 3, finding 1: when the move fails after the empty
    read-only folder was removed, it is made again read-only."""
    (tmp_path / "empty").mkdir()
    os.chmod(tmp_path / "empty", stat.S_IREAD)
    fd = _hold_folder(tmp_path)
    try:
        with pytest.raises(OSError):
            _rename_in(tmp_path, fd, "missing", "empty")
    finally:
        os.close(fd)
    assert (tmp_path / "empty").is_dir()
    assert not os.stat(tmp_path / "empty").st_mode & stat.S_IWRITE, "made again writable"
