"""TCW-256: a folder inside a store that this user may not read is reported by
`tcw validate`, and the commands that convert, move or remove records refuse
beside it, before anything is changed. TCW-208 covers a store closed whole."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest
import yaml

from tcw.store.fs import FsCapabilitiesStore, FsTaxonomyStore
from tests.objectcli import item, obj, project, store, tcw  # noqa: F401
from tests.projectfiles import config_file, connect_projects, write_config_file, write_manifest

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
    obj(root, "taxonomy", "till", name="Till", kind="Vocabulary")
    obj(root, "taxonomy", "till/drawer", name="Drawer", kind="Vocabulary",
        parent="shop.taxonomy/till")
    obj(root, "taxonomy", "stock", name="Stock", kind="Vocabulary")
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


@pytest.mark.parametrize("inside", [
    "stock",                         # beside the other terms
    "group/only",                    # in a folder of its own
    "till/resources", "till/drawer"])
def test_validate_says_nothing_else_about_it(shop, tcw, shut, inside):
    """Not that its files are no object's, nor that the folder above it holds
    no object: neither is known."""
    folder = store(shop, "taxonomy") / inside
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "deeper").mkdir()
    for name in ("note.md", "note.yaml"):
        (folder / name).write_text("a: 1\n")
    shut(folder)
    ran = tcw(["validate"], shop)
    assert ran.out.splitlines() == [f"error: docs/taxonomy/{inside}: cannot be read, so what "
                                    f"it holds is not checked"], ran
    assert ran.code == 1, ran


def test_an_entry_is_shown_without_the_files_it_may_not_read(shop, tcw, shut):
    """On Python 3.11 and 3.12, `resources/` that lists its names and lets
    none be read stopped `show` with "Permission denied"."""
    folder = store(shop, "taxonomy") / "till" / "resources"
    folder.mkdir()
    (folder / "note.txt").write_text("x")
    shut(folder)
    ran = tcw(["taxonomy", "show", "till"], shop)
    assert ran.code == 0 and "Till" in ran.out, ran


def test_a_closed_stage_folder_of_a_work_item(shop, tcw, shut):
    folder = item(shop, "2026-10-22-a")
    (folder / "spec").mkdir()
    (folder / "spec" / "spec.md").write_text("About [it](tcw://shop.taxonomy/till).\n")
    shut(folder / "spec")
    ran = tcw(["validate"], shop)
    assert ran.code == 1 and ran.out.count("cannot be read") == 1, ran
    assert "docs/work/2026-10-22-a/spec: cannot be read" in ran.out, ran
    ran = tcw(["taxonomy", "rename", "till", "desk"], shop)
    assert ran.code != 0 and "2026-10-22-a/spec" in ran.err, ran
    assert (store(shop, "taxonomy") / "till").is_dir()


def test_the_check_of_one_object_names_a_closed_folder_in_it(shop, shut):
    """What `tcw serve` asks after a save."""
    shut(store(shop, "taxonomy") / "till" / "drawer")
    found = FsTaxonomyStore.open(shop).check("till")
    assert [(f.where, f.message) for f in found] == [
        ("docs/taxonomy/till/drawer", "cannot be read, so what it holds is not checked")]


@pytest.mark.parametrize("closed", ["capabilities", "work"])
def test_a_move_refuses_beside_a_store_closed_whole(shop, tcw, shut, closed):
    obj(shop, "capabilities", "pay", name="Pay", Status="Supported",
        Subject=["shop.taxonomy/till"])
    item(shop, "2026-10-22-a")
    refused(shop, tcw, store(shop, closed), shut, "taxonomy", "rename", "till", "desk")


def test_a_move_refuses_beside_a_configured_store_below_a_closed_folder(shop, tcw, shut):
    (shop / "far").mkdir()
    store(shop, "capabilities").rename(shop / "far" / "caps")
    path = config_file(shop)
    config = yaml.safe_load(path.read_text())
    config["capabilities"] = {"path": "far/caps"}
    write_config_file(path, yaml.safe_dump(config, sort_keys=False))
    refused(shop, tcw, shop / "far", shut, "taxonomy", "rename", "till", "desk")


@pytest.fixture
def fetched(shop, tmp_path):
    """The capabilities of `shop` in a checkout of the repository it declares."""
    clone = tmp_path / "clone"
    clone.mkdir()
    subprocess.run(["git", "init", "-q", str(clone)], check=True)
    caps = store(shop, "capabilities").rename(clone / "caps")
    path = config_file(shop)
    config = yaml.safe_load(path.read_text())
    config["capabilities"] = {"repository": {
        "url": "https://example.invalid/caps.git", "path": "caps", "checkout": str(clone)}}
    write_config_file(path, yaml.safe_dump(config, sort_keys=False))
    assert FsCapabilitiesStore.open(shop).root == caps.resolve()
    return caps


def test_a_move_refuses_beside_a_fetched_store_closed_whole(shop, tcw, shut, fetched):
    ran = refused(shop, tcw, fetched, shut, "taxonomy", "rename", "till", "desk")
    assert ran.err.count(str(fetched)) == 1, ran


def test_validate_reports_a_fetched_store_closed_whole_once(shop, tcw, shut, fetched):
    (fetched / "loose.md").write_text("x")
    shut(fetched)
    ran = tcw(["validate"], shop)
    assert ran.code == 1, ran
    assert ran.out.splitlines() == [f"error: {fetched}: cannot be read: Permission denied"], ran


@pytest.mark.parametrize("where", ["taxonomy/till/resources", "work/2026-10-22-a/spec"])
def test_a_folder_below_an_objects_own_is_not_passed_over(shop, tcw, shut, where):
    """It may hold a document with a link, which a rename rewrites."""
    item(shop, "2026-10-22-a")
    folder = shop / "docs" / where / "sub"
    folder.mkdir(parents=True)
    (folder / "n.md").write_text("[it](tcw://shop.taxonomy/stock)\n")
    refused(shop, tcw, folder, shut, "taxonomy", "rename", "stock", "goods")
    shut(folder)
    ran = tcw(["validate"], shop)
    assert ran.out.splitlines() == [f"error: docs/{where}/sub: cannot be read, so what it holds "
                                    f"is not checked"], ran


def test_a_hidden_folder_stops_no_rename(shop, tcw, shut):
    folder = store(shop, "taxonomy") / "till" / ".cache"
    folder.mkdir()
    (folder / "n.md").write_text("x")
    shut(folder)
    ran = tcw(["taxonomy", "rename", "stock", "goods"], shop)
    assert ran.code == 0, ran


@pytest.mark.parametrize("closed", ["", "pay"])
def test_a_term_is_not_removed_while_a_capability_cannot_be_read(shop, tcw, shut, closed):
    refused(shop, tcw, store(shop, "capabilities") / closed, shut, "taxonomy", "rm", "stock")


def test_a_reset_refuses_and_says_why(tmp_path, tcw, shut):
    up = project(tmp_path, "up", work={})
    obj(up, "capabilities", "pay", name="Pay", Status="Supported")
    root = project(tmp_path, "shop", work={})
    path = config_file(root)
    config = yaml.safe_load(path.read_text())
    config["parents"] = [{"id": "up", "inherit": ["capabilities"]}]
    write_config_file(path, yaml.safe_dump(config, sort_keys=False))
    write_manifest(root, {"up": "../up"})
    folder = obj(root, "capabilities", "pay", Status="Missing") / "resources"
    folder.mkdir()
    ran = refused(root, tcw, folder, shut, "capabilities", "reset", "pay")
    assert "nested" not in ran.err and "make it readable first" in ran.err, ran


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


# -- TCW-258: a store below a closed folder --------------------------------------

def reasons(ran) -> list[str]:
    return [line for line in ran.out.splitlines() if line.startswith("error:")]


def test_a_move_refuses_while_the_clone_holding_a_store_is_closed(shop, tcw, shut, fetched):
    refused(shop, tcw, fetched.parent, shut, "taxonomy", "rename", "till", "desk")


def test_validate_says_that_the_clone_cannot_be_read(shop, tcw, shut, fetched):
    shut(fetched.parent)
    ran = tcw(["validate"], shop)
    assert ran.code == 1, ran
    assert reasons(ran) == [f"error: .tcw/tcw-config.yaml: capabilities: capabilities.repository: "
                            f"{fetched.parent} cannot be read: Permission denied"], ran
    assert "not a clone" not in ran.out and "store at" not in ran.out, ran


@pytest.fixture
def placed(shop, tmp_path):
    """The capabilities of `shop` in a project a manifest places, a checkout of
    the repository they are declared in."""
    recs = project(tmp_path, "recs", work={})
    caps = store(shop, "capabilities").rename(recs / "caps")
    path = config_file(shop)
    config = yaml.safe_load(path.read_text())
    config["capabilities"] = {"repository": {
        "url": "https://example.invalid/recs.git", "path": "caps",
        "checkout": str(tmp_path / "never-fetched")}}
    config["parents"] = [{"id": "recs", "inherit": "none"}]
    write_config_file(path, yaml.safe_dump(config, sort_keys=False))
    write_manifest(shop, {"recs": {"path": "../recs",
                                   "repository": "https://example.invalid/recs.git"}})
    assert FsCapabilitiesStore.open(shop).root == caps.resolve()
    return recs


def test_a_move_refuses_while_the_checkout_holding_a_store_is_closed(shop, tcw, shut, placed):
    refused(shop, tcw, placed, shut, "taxonomy", "rename", "till", "desk")


def test_a_closed_checkout_is_not_one_to_fetch(shop, tcw, shut, placed):
    shut(placed)
    ran = tcw(["validate"], shop)
    assert ran.code == 1 and "has not been provisioned" not in ran.out, ran
    assert f"capabilities.repository: {placed} cannot be read: " in ran.out, ran


def test_a_closed_checkout_of_a_project_nothing_connects_stops_no_move(shop, tcw, shut, placed):
    """Its store would not be used if it were open either."""
    path = config_file(shop)
    config = yaml.safe_load(path.read_text())
    del config["parents"]
    write_config_file(path, yaml.safe_dump(config, sort_keys=False))
    shut(placed)
    ran = tcw(["taxonomy", "rename", "stock", "goods"], shop)
    assert ran.code == 0, ran


@pytest.mark.parametrize("by", ["a personal entry", "the variable"])
@pytest.mark.parametrize("to", ["open", "absent"])
def test_a_closed_checkout_that_was_overruled_stops_no_move(shop, tcw, shut, placed, tmp_path,
                                                            monkeypatch, by, to):
    """The folder in use has no store, and the closed one would not be used
    if it were open."""
    other = tmp_path / "other"
    if to == "open":
        project(tmp_path, "recs", work={}, name="other")
    if by == "the variable":
        monkeypatch.setenv("TCW_PROJECT_RECS", str(other))
    else:
        monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
        write_manifest(shop, {"recs": {"path": "../other",
                                       "repository": "https://example.invalid/recs.git"}},
                       local=True)
    if by == "the variable" and to == "absent":
        pytest.skip("a variable naming a folder that is not there decides nothing")
    shut(placed)
    ran = tcw(["taxonomy", "rename", "stock", "goods"], shop)
    assert ran.code == 0, ran


def test_a_move_refuses_while_a_closed_checkout_is_answered_for_by_a_clone(shop, tcw, shut,
                                                                           placed, tmp_path):
    import shutil
    clone = tmp_path / "never-fetched"
    shutil.copytree(placed / "caps", clone / "caps")
    (clone / ".git").mkdir()
    refused(shop, tcw, placed, shut, "taxonomy", "rename", "till", "desk")


def fetched_beside(placed, tmp_path):
    """The same store in the fetched clone as well."""
    import shutil
    clone = tmp_path / "never-fetched"
    shutil.copytree(placed, clone, ignore=shutil.ignore_patterns(".tcw"))
    (clone / ".git").mkdir(exist_ok=True)
    return clone


def test_another_project_s_entry_for_a_closed_checkout_stops_no_move(shop, tcw, shut, placed,
                                                                     tmp_path):
    """`shop` finds `recs` in an open folder with no store; only its other
    parent's manifest names the closed one, which `shop` would not use."""
    project(tmp_path, "recs", work={}, name="other")
    url = "https://example.invalid/recs.git"
    write_manifest(shop, {"recs": {"path": "../other", "repository": url},
                          "plan": {"path": "../plan"}})
    path = config_file(shop)
    config = yaml.safe_load(path.read_text())
    config["parents"].append({"id": "plan", "inherit": "none"})
    write_config_file(path, yaml.safe_dump(config, sort_keys=False))
    plan = project(tmp_path, "plan", work={})
    connect_projects(plan, "parent", "recs", inherit="none")
    write_manifest(plan, {"recs": {"path": "../recs", "repository": url}})
    shut(placed)
    ran = tcw(["taxonomy", "rename", "stock", "goods"], shop)
    assert ran.code == 0, ran


def test_a_personal_entry_need_not_name_the_repository(shop, tcw, shut, placed, monkeypatch):
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    write_manifest(shop, {"recs": {"path": "../not-here",
                                   "repository": "https://example.invalid/recs.git"}})
    write_manifest(shop, {"recs": {"path": "../recs"}}, local=True)
    refused(shop, tcw, placed, shut, "taxonomy", "rename", "till", "desk")


def test_a_store_at_its_own_path_does_not_wait_for_a_closed_checkout(shop, tcw, shut, placed,
                                                                     tmp_path):
    """Its path is inside the declared checkout, and is what is used."""
    fetched_beside(placed, tmp_path)
    path = config_file(shop)
    config = yaml.safe_load(path.read_text())
    config["capabilities"]["path"] = "../never-fetched/caps"
    write_config_file(path, yaml.safe_dump(config, sort_keys=False))
    shut(placed)
    ran = tcw(["taxonomy", "rename", "stock", "goods"], shop)
    assert ran.code == 0, ran


def test_validate_names_a_closed_folder_a_clone_answers_for(shop, tcw, shut, placed, tmp_path):
    """The checkout is open, so no manifest entry's error says it."""
    (placed / "deep").mkdir()
    (placed / "caps").rename(placed / "deep" / "caps")
    path = config_file(shop)
    config = yaml.safe_load(path.read_text())
    config["capabilities"]["repository"]["path"] = "deep/caps"
    write_config_file(path, yaml.safe_dump(config, sort_keys=False))
    fetched_beside(placed, tmp_path)
    shut(placed / "deep")
    ran = tcw(["validate"], shop)
    assert ran.code == 1 and ran.out.count("cannot be read") == 1, ran
    assert f"{placed / 'deep' / 'caps'}: cannot be read: Permission denied" in ran.out, ran
    refused(shop, tcw, placed / "deep", shut, "taxonomy", "rename", "till", "desk")


@pytest.mark.parametrize("cloned", [True, False])
def test_a_checkout_that_can_be_looked_into_and_has_no_store_is_passed_over(shop, tcw, placed,
                                                                            tmp_path, cloned):
    """Its names cannot be listed, but that it has no `caps` can be seen."""
    if cloned:
        fetched_beside(placed, tmp_path)
    (placed / "caps").rename(tmp_path / "caps-aside")
    placed.chmod(0o111)
    try:
        checked = tcw(["validate"], shop)
        moved = tcw(["taxonomy", "rename", "stock", "goods"], shop)
    finally:
        placed.chmod(0o700)
    assert (checked.code, moved.code) == (0, 0), (checked, moved)


def test_a_clone_behind_a_link_is_known_to_be_there(shop, tcw, shut, placed, tmp_path):
    clone = fetched_beside(placed, tmp_path)
    (tmp_path / "cache").mkdir()
    clone.rename(tmp_path / "cache" / "clone")
    clone.symlink_to(tmp_path / "cache" / "clone", target_is_directory=True)
    placed.rename(tmp_path / "elsewhere")
    before = files(shop)
    shut(tmp_path / "cache")
    ran = tcw(["taxonomy", "rename", "till", "desk"], shop)
    assert ran.code == 1 and f"{clone}: Permission denied" in ran.err, ran
    assert files(shop) == before


def test_a_store_that_was_never_fetched_stops_no_move(shop, tcw, placed, tmp_path):
    placed.rename(tmp_path / "elsewhere")
    ran = tcw(["taxonomy", "rename", "stock", "goods"], shop)
    assert ran.code == 0, ran


def test_a_clone_that_cannot_be_looked_at_stops_no_move(shop, tcw, tmp_path):
    """Whether it was ever fetched is not known (TCW-208)."""
    store(shop, "capabilities").rename(tmp_path / "caps-aside")
    path = config_file(shop)
    config = yaml.safe_load(path.read_text())
    cache = tmp_path / "cache"
    cache.mkdir()
    config["capabilities"] = {"repository": {
        "url": "https://example.invalid/caps.git", "checkout": str(cache / "clone")}}
    write_config_file(path, yaml.safe_dump(config, sort_keys=False))
    cache.chmod(0)
    try:
        checked = tcw(["validate"], shop)
        moved = tcw(["taxonomy", "rename", "stock", "goods"], shop)
    finally:
        cache.chmod(0o700)
    assert (checked.code, moved.code) == (0, 0), (checked, moved)
    assert "has not been provisioned here" in checked.out, checked


def test_a_folder_that_is_no_clone_is_still_called_that(shop, tcw, fetched, tmp_path):
    (fetched.parent / ".git").rename(tmp_path / "git-aside")
    fetched.rename(tmp_path / "caps-aside")
    ran = tcw(["validate"], shop)
    assert ran.code == 1 and "already exists and is not a clone" in ran.out, ran


def test_why_a_taxonomy_is_closed_is_said_once_for_a_link(shop, tcw, shut, tmp_path):
    obj(shop, "capabilities", "pay", name="Pay", Status="Supported",
        Subject=["shop.taxonomy/till"])
    real = store(shop, "taxonomy").rename(tmp_path / "terms")
    store(shop, "taxonomy").symlink_to(real, target_is_directory=True)
    shut(real)
    ran = tcw(["validate"], shop)
    assert ran.code == 1 and ran.out.count("cannot be read") == 1, ran
    assert len(reasons(ran)) == 1, ran


def test_a_hidden_folder_that_only_lists_its_files_is_named_once(shop, tcw):
    hidden = store(shop, "taxonomy") / ".notes"
    hidden.mkdir()
    for name in ("a.yaml", "b.yaml", "c.md"):
        (hidden / name).write_text("x: 1\n")
    hidden.chmod(0o444)
    try:
        ran = tcw(["validate"], shop)
    finally:
        hidden.chmod(0o700)
    assert ran.code == 1, ran
    assert reasons(ran) == ["error: docs/taxonomy/.notes: cannot be read: Permission denied"], ran
    assert "skipped" not in ran.out, ran
