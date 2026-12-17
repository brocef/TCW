"""A removal that cannot finish deletes everything it can, names every file it
did delete and says the removal was partial (TCW-73 review fix S2). Covers `taxonomy rm`,
`capabilities rm` and `capabilities reset`, which all delete through
`FsTreeStore._rm`."""

import os
import re
from pathlib import Path

import pytest
import yaml

from tcw.cli import main
from tcw.store.fs import FsCapabilitiesStore, init
from tests.projectfiles import write_config, write_manifest
from tests.statefiles import STATE_OF, write_state, CAPABILITY_STATE, TAXONOMY_STATE

pytestmark = pytest.mark.skipif(
    hasattr(os, "geteuid") and os.geteuid() == 0,
    reason="root deletes from a read-only folder, so nothing fails partway")


_HELD: dict = {}


def locked(folder: Path):
    """Make `folder` hold one file that cannot be deleted: the folder is
    read-only, so its entries cannot be unlinked. Windows ignores a folder's
    mode when deleting inside it, but refuses to delete a file that is
    open, so there the file is held open instead."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "stuck.txt").write_text("x")
    if os.name == "nt":
        _HELD[folder] = open(folder / "stuck.txt")
    else:
        folder.chmod(0o555)
    return folder


def unlock(folder: Path) -> None:
    if os.name == "nt":
        _HELD.pop(folder).close()
    else:
        folder.chmod(0o755)


def check(err: str, store_root: Path, top: Path) -> None:
    """Every `removed` line names a file now gone; every file gone is named;
    the error says the removal was partial and names what is still there."""
    named = {Path(line.split(" ", 1)[1]).resolve()
             for line in err.splitlines() if line.startswith("removed ")}
    assert named, err
    assert all(not p.exists() for p in named), err
    state = top / STATE_OF[store_root.name]
    assert state.resolve() in named or not state.exists()
    for p in named:
        assert store_root.resolve() in p.parents
    errors = [line for line in err.splitlines() if line.startswith("tcw ")]
    assert len(errors) == 1, err
    assert "removal was partial" in errors[0] and "stuck.txt" in errors[0], err
    assert "Errno" not in errors[0].split("(")[0], err
    # Everything that could be deleted was, whatever order the folder lists
    # its entries in: only what sits in the locked folder is left.
    left = [p for p in top.rglob("*") if p.is_file()]
    assert all(p.parent.name in {"kid", "files"} for p in left), (left, err)


def project(tmp_path: Path) -> Path:
    root = tmp_path / "solo"
    root.mkdir()
    init(["taxonomy", "capabilities"], root, "solo")
    return root


def test_taxonomy_rm_stopped_partway(tmp_path, monkeypatch, capsys):
    root = project(tmp_path)
    d = root / "docs" / "taxonomy" / "zed"
    d.mkdir()
    write_state(d / TAXONOMY_STATE, yaml.safe_dump({"name": "zed"}))
    (d / "description.md").write_text("")
    kid = locked(d / "kid")
    monkeypatch.chdir(root)
    try:
        code = main(["taxonomy", "rm", "zed"])
    finally:
        unlock(kid)
    printed = capsys.readouterr()
    assert code == 1 and printed.out == "", printed
    check(printed.err, root / "docs" / "taxonomy", d)


def test_capabilities_rm_stopped_partway(tmp_path, monkeypatch, capsys):
    root = project(tmp_path)
    d = root / "docs" / "capabilities" / "pay"
    d.mkdir()
    write_state(d / CAPABILITY_STATE, yaml.safe_dump({"name": "Pay", "Status": "Supported"}))
    (d / "description.md").write_text("")
    kid = locked(d / "files")
    monkeypatch.chdir(root)
    try:
        code = main(["capabilities", "rm", "pay"])
    finally:
        unlock(kid)
    printed = capsys.readouterr()
    assert code == 1 and printed.out == "", printed
    check(printed.err, root / "docs" / "capabilities", d)


def test_capabilities_reset_stopped_partway(tmp_path, monkeypatch, capsys):
    base = project(tmp_path)
    write_config(base, "id: base\n")
    d = base / "docs" / "capabilities" / "login"
    d.mkdir()
    write_state(d / CAPABILITY_STATE, yaml.safe_dump({"name": "Login", "Status": "Supported"}))
    (d / "description.md").write_text("")
    child = tmp_path / "child"
    child.mkdir()
    init(["taxonomy", "capabilities"], child, "child")
    # `base` is `child`'s parent passing capabilities.
    write_config(child,
        "id: child\nparents:\n- id: base\n  inherit: [capabilities]\n")
    write_manifest(child, {"base": "../solo"})
    FsCapabilitiesStore.open(child).set("login", {"Status": "Missing"})
    override = child / "docs" / "capabilities" / "login"
    assert (override / CAPABILITY_STATE).is_file()
    kid = locked(override / "files")
    monkeypatch.chdir(child)
    try:
        code = main(["capabilities", "reset", "login"])
    finally:
        unlock(kid)
    printed = capsys.readouterr()
    assert code == 1 and printed.out == "", printed
    check(printed.err, child / "docs" / "capabilities", override)


class _FoldersFirst:
    """An `os.scandir` result that lists folders before files: the order that
    made a bare `rmtree` stop before it had deleted anything (CI's Linux,
    Python 3.11)."""

    def __init__(self, it):
        self._it = it
        self._entries = iter(sorted(it, key=lambda e: not e.is_dir(follow_symlinks=False)))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._it.close()

    def __iter__(self):
        return self

    def __next__(self):
        # `os.walk`, which `shutil.rmtree` uses on Windows, calls `next`.
        return next(self._entries)

    def close(self):
        self._it.close()


def test_a_removal_deletes_everything_it_can_whatever_the_listing_order(
        tmp_path, monkeypatch, capsys):
    root = project(tmp_path)
    d = root / "docs" / "taxonomy" / "zed"
    d.mkdir()
    write_state(d / TAXONOMY_STATE, yaml.safe_dump({"name": "zed"}))
    (d / "description.md").write_text("")
    kid = locked(d / "kid")
    real = os.scandir
    monkeypatch.setattr(os, "scandir", lambda *a, **k: _FoldersFirst(real(*a, **k)))
    monkeypatch.chdir(root)
    try:
        code = main(["taxonomy", "rm", "zed"])
    finally:
        unlock(kid)
    printed = capsys.readouterr()
    assert code == 1 and printed.out == "", printed
    check(printed.err, root / "docs" / "taxonomy", d)
    assert "2 of 3 files removed" in printed.err, printed.err


# --- TCW-236: a read-only file is removed on Windows too -----------------------

windows = pytest.mark.skipif(
    os.name != "nt", reason="the read-only attribute stops a delete only on Windows")


def read_only_file(top: Path) -> Path:
    """A read-only file in `top`'s `resources/` folder."""
    import stat
    f = top / "resources" / "locked.txt"
    f.parent.mkdir(parents=True)
    f.write_text("x")
    os.chmod(f, stat.S_IREAD)
    return f


def _object(tmp_path: Path, command: str) -> tuple[Path, list[str], Path, Path]:
    """`(cwd, argv, store root, object folder)` for one object `command`
    removes, as the tests above build each one."""
    if command == "taxonomy rm":
        root = project(tmp_path)
        d = root / "docs" / "taxonomy" / "zed"
        d.mkdir()
        write_state(d / TAXONOMY_STATE, yaml.safe_dump({"name": "zed"}))
        (d / "description.md").write_text("")
        return root, ["taxonomy", "rm", "zed"], root / "docs" / "taxonomy", d
    if command == "capabilities rm":
        root = project(tmp_path)
        d = root / "docs" / "capabilities" / "pay"
        d.mkdir()
        write_state(d / CAPABILITY_STATE,
                    yaml.safe_dump({"name": "Pay", "Status": "Supported"}))
        (d / "description.md").write_text("")
        return root, ["capabilities", "rm", "pay"], root / "docs" / "capabilities", d
    base = project(tmp_path)
    write_config(base, "id: base\n")
    d = base / "docs" / "capabilities" / "login"
    d.mkdir()
    write_state(d / CAPABILITY_STATE, yaml.safe_dump({"name": "Login", "Status": "Supported"}))
    (d / "description.md").write_text("")
    child = tmp_path / "child"
    child.mkdir()
    init(["taxonomy", "capabilities"], child, "child")
    write_config(child, "id: child\nparents:\n- id: base\n  inherit: [capabilities]\n")
    write_manifest(child, {"base": "../solo"})
    FsCapabilitiesStore.open(child).set("login", {"Status": "Missing"})
    override = child / "docs" / "capabilities" / "login"
    return child, ["capabilities", "reset", "login"], child / "docs" / "capabilities", override


@windows
@pytest.mark.parametrize("command", ["taxonomy rm", "capabilities rm", "capabilities reset"])
def test_rm_removes_a_read_only_file(tmp_path, monkeypatch, capsys, command):
    root, argv, store_root, top = _object(tmp_path, command)
    locked_file = read_only_file(top)
    monkeypatch.chdir(root)
    code = main(argv)
    printed = capsys.readouterr()
    assert code == 0, printed.err
    assert "removal was partial" not in printed.err
    removed = [line for line in printed.err.splitlines() if line.startswith("removed ")]
    assert any(line.endswith("resources/locked.txt") for line in removed), printed.err
    assert not locked_file.exists() and not top.exists()


@windows
def test_a_file_held_open_keeps_its_read_only_attribute(tmp_path, monkeypatch, capsys):
    """A file refused for another reason than the attribute is still
    reported, and is left read-only, as it was found."""
    import stat
    root, argv, store_root, top = _object(tmp_path, "taxonomy rm")
    locked_file = read_only_file(top)
    monkeypatch.chdir(root)
    with open(locked_file):
        code = main(argv)
    printed = capsys.readouterr()
    assert code == 1, printed.err
    assert "removal was partial" in printed.err and "locked.txt" in printed.err
    assert locked_file.exists()
    assert not os.lstat(locked_file).st_mode & stat.S_IWRITE
