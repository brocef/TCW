"""TCW-256: a folder inside a store that this user may not read is reported by
`tcw validate`, and the commands that convert, move or remove records refuse
beside it, before anything is changed. TCW-208 covers a store closed whole."""

from __future__ import annotations

import os
import sys

import pytest
import yaml

from tests.objectcli import obj, project, store, tcw  # noqa: F401
from tests.projectfiles import config_file, write_config_file

pytestmark = pytest.mark.skipif(
    sys.platform == "win32" or (hasattr(os, "geteuid") and os.geteuid() == 0),
    reason="needs a folder that its owner may not read")


@pytest.fixture(params=[0, 0o444], ids=["closed", "listed only"])
def shut(request):
    """Closes a folder for the rest of the test."""
    done = []

    def close(folder):
        folder.chmod(request.param)
        done.append(folder)
        return folder
    yield close
    for folder in reversed(done):
        folder.chmod(0o700)


@pytest.fixture
def shop(tmp_path):
    root = project(tmp_path, "shop", work={})
    for path in ("till", "till/drawer", "stock"):
        obj(root, "taxonomy", path, name=path, kind="Vocabulary")
    obj(root, "capabilities", "pay", name="Pay", Status="Supported")
    return root


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and ".git" not in p.parts}


def refused(root, tcw, folder, shut, *argv):
    """`argv` refuses naming `folder`, and no file differs once it is open."""
    before = files(root)
    shut(folder)
    ran = tcw(argv, root)
    folder.chmod(0o700)
    assert ran.code != 0 and "cannot be read" in ran.err, ran
    assert folder.name in ran.err and "Traceback" not in ran.err, ran
    assert files(root) == before
    return ran


def test_validate_says_it_once(shop, tcw, shut):
    shut(store(shop, "taxonomy") / "till" / "drawer")
    ran = tcw(["validate"], shop)
    assert ran.code == 1, ran
    said = [line for line in ran.out.splitlines() if "drawer" in line]
    assert said == ["error: docs/taxonomy/till/drawer: cannot be read, so what it holds "
                    "is not checked"], ran


def test_a_conversion_refuses(shop, tcw, shut):
    ran = refused(shop, tcw, store(shop, "taxonomy") / "till" / "drawer", shut,
                  "project", "convert-records", "--to", "front-matter")
    assert "record-layout" not in config_file(shop).read_text(), ran


@pytest.mark.parametrize("argv", [
    ("taxonomy", "rename", "till", "desk"),            # the closed one is inside it
    ("taxonomy", "rename", "stock", "goods"),          # and here it might name it
    ("capabilities", "rename", "pay", "settle")])
def test_a_move_refuses(shop, tcw, shut, argv):
    refused(shop, tcw, store(shop, "taxonomy") / "till" / "drawer", shut, *argv)


@pytest.mark.parametrize("inside", ["drawer", "resources", ".hidden"])
def test_a_removal_refuses(shop, tcw, shut, inside):
    folder = store(shop, "taxonomy") / "till" / inside
    folder.mkdir(exist_ok=True)
    (folder / "note.txt").write_text("x")
    refused(shop, tcw, folder, shut, "taxonomy", "rm", "till")


def test_why_a_taxonomy_is_closed_is_said_once_for_a_path_with_dots(tmp_path, tcw, shut):
    """The finding gives the path as configured, the store its resolved one."""
    root = project(tmp_path, "shop", work={})
    terms = tmp_path / "terms"
    terms.mkdir()
    path = config_file(root)
    config = yaml.safe_load(path.read_text())
    config["taxonomy"] = {"path": "../terms"}
    write_config_file(path, yaml.safe_dump(config, sort_keys=False))
    obj(root, "capabilities", "pay", name="Pay", Status="Supported",
        Subject=["shop.taxonomy/till"])
    shut(terms)
    ran = tcw(["validate"], root)
    assert [line for line in ran.out.splitlines() if line.startswith("error:")
            and "cannot be read" not in line] == [], ran
    assert ran.out.count("cannot be read") == 1, ran
