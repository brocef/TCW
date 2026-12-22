"""TCW-166: migrate places an already-migrated related project's relatives
where TCW 4 looks for them after the migration.

For a migrated member `M`, a project `X` it names is placed by the first of
M's own manifests, the manifests of M's 4.0 ancestors (the reverse of M's
load order), the manifests of the 4.0 projects below M, the search, and the
manifests reached in passing; every entry's folder is read by TCW 4's rule
for a linked worktree. M6 leaves the active project's own entry out only
when no 4.0 ancestor's or lower project's manifest would decide otherwise.
Where the answer would depend on the order TCW 4 happens to read the
family in, the run stops with B20.

Each fixture is checked against TCW 4 itself where the plan asks for it, so
an expectation here is TCW 4's answer, not this module's guess.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from tcw.errors import ProjectGraphError
from tcw.migrate import legacy
from tcw.migrate.family import personal_entries, read_family
from tcw.store.project import FsProjectRegistry, forget_registries
from tests.migrate.test_migrate_config import make
from tests.objectcli import tcw  # noqa: F401  (a fixture)
from tests.projectfiles import write_config, write_manifest

URL = "https://example.com/x.git"


def proj4(root: Path, project_id: str, *, parents: list[str],
          children: list[str]) -> Path:
    """A TCW 4 project at `root`; `parents` and `children` are given every
    time, since the lookup branches on both."""
    data: dict = {"id": project_id}
    if parents:
        data["parents"] = list(parents)
    if children:
        data["children"] = list(children)
    write_config(root, yaml.safe_dump(data, sort_keys=False))
    return root.resolve()


def proj3(root: Path, text: str, *, git: bool) -> Path:
    """A TCW 3.x project at `root` whose root `tcw-config.yaml` is `text`."""
    return make(root, {"tcw-config.yaml": text}, git=git).resolve()


def family_of(folder: Path):
    data = legacy.read_3x_layers(folder).shared.data
    return read_family(folder, data["id"], data)


def tcw4_answer(start: Path, project_id: str, asker: Path) -> Path:
    """TCW 4's own answer: the folder of `project_id`, asked from `asker`, in
    a command run in `start`."""
    forget_registries()
    try:
        return FsProjectRegistry.open(start).project_folder(project_id, asker)
    finally:
        forget_registries()


def git(root: Path, *argv: str) -> str:
    return subprocess.run(["git", "-C", str(root), *argv], check=True,
                          capture_output=True, text=True, encoding="utf-8",
                          stdin=subprocess.DEVNULL).stdout


def commit_all(repo: Path) -> None:
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x")


def codes(family) -> list[str]:
    return [b.code for b in family.blockers]


# ── Criterion 1: an entry only in an ancestor's manifest ────────────────────

def ancestor_layout(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Reproduction 1: `ws/m` (4.0) names parents `g` and `x`; `ws/g`'s
    manifest places `x` at `far/x`; `m`'s own has no entry; `ws/a` (3.x)
    names `m` as its parent. Returns `a`, `m` and `far/x`."""
    ws = tmp_path / "ws"
    m = proj4(ws / "m", "m", parents=["g", "x"], children=[])
    g = proj4(ws / "g", "g", parents=[], children=[])
    write_manifest(g, {"x": "../../far/x"})
    far = proj4(tmp_path / "far/x", "x", parents=[], children=[])
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    return a, m, far


def test_an_entry_only_in_a_migrated_members_ancestors_manifest(tmp_path):
    a, m, far = ancestor_layout(tmp_path)
    assert tcw4_answer(m, "x", m) == far
    found = family_of(a)
    member = found.member("x", "t", "f")
    assert found.blockers == []
    assert member is not None and member.folder == far


# ── Criteria 2 and 3: a relative entry read from a linked worktree ─────────

def worktree_layout(tmp_path: Path, entry) -> tuple[Path, Path]:
    """Reproduction 2: a repository `code/r` holding `a` (3.x) and `m` (4.0,
    parent `x`, its manifest's entry for `x` being `entry`); a 4.0 `x` at
    `code/x`, beside the repository; a linked worktree of `r` at
    `elsewhere/w`. Returns the worktree's `a` and `m`."""
    r = tmp_path / "code/r"
    proj3(r / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    m = proj4(r / "m", "m", parents=["x"], children=[])
    write_manifest(m, {"x": entry})
    proj4(tmp_path / "code/x", "x", parents=[], children=[])
    git(r, "init", "-q")
    commit_all(r)
    w = tmp_path / "elsewhere/w"
    w.parent.mkdir(parents=True, exist_ok=True)
    git(r, "worktree", "add", "-q", "--detach", str(w))
    return (w / "a").resolve(), (w / "m").resolve()


def test_a_relative_entry_read_from_a_linked_worktree(tmp_path):
    wa, wm = worktree_layout(tmp_path, "../../x")
    x = (tmp_path / "code/x").resolve()
    assert tcw4_answer(wm, "x", wm) == x
    found = family_of(wa)
    member = found.member("x", "t", "f")
    assert found.blockers == []
    assert member is not None and member.folder == x


def test_a_relative_entry_naming_a_repository_is_read_as_written(tmp_path):
    wa, wm = worktree_layout(tmp_path, {"path": "../../x", "repository": URL})
    there = proj4(tmp_path / "elsewhere/x", "x", parents=[], children=[])
    git(there, "init", "-q")
    git(there, "remote", "add", "origin", URL)
    assert tcw4_answer(wm, "x", wm) == there
    found = family_of(wa)
    member = found.member("x", "t", "f")
    assert found.blockers == []
    assert member is not None and member.folder == there


# ── Criteria 4 and 5: M6 and a 4.0 ancestor's manifest ──────────────────────

def m6_layout(tmp_path: Path, *, overruled: bool) -> Path:
    """Reproduction 3: `ws/a` (3.x) names parent `m` and upstream `x`;
    `ws/m` (4.0), whose manifest places `x` at `far/x` when `overruled`;
    a 4.0 `x` at both `ws/x` and `far/x`. Returns `a`."""
    ws = tmp_path / "ws"
    m = proj4(ws / "m", "m", parents=[], children=[])
    if overruled:
        write_manifest(m, {"x": "../../far/x"})
    proj4(ws / "x", "x", parents=[], children=[])
    proj4(tmp_path / "far/x", "x", parents=[], children=[])
    return proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n"
                           "  upstream:\n    x: ../x\n", git=True)


def test_m6_writes_an_entry_a_migrated_ancestors_manifest_would_overrule(tcw, tmp_path):
    a = m6_layout(tmp_path, overruled=True)
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done.err
    assert "A12" not in done.err, done.err
    assert "is found at" not in done.err
    written = yaml.safe_load((a / ".tcw/tcw-manifest.yaml").read_text())
    assert written["projects"] == {"x": {"path": "../x"}}
    forget_registries()
    path = tcw(["project", "path", "x"], a)
    assert path.code == 0, path.err
    assert path.out.strip() == str((tmp_path / "ws/x").resolve())


@pytest.mark.parametrize("damaged", ["tcw-manifest.yaml", "tcw-manifest.local.yaml"])
def test_m6_writes_an_entry_where_an_ancestors_manifest_has_a_problem(
        tcw, tmp_path, monkeypatch, damaged):
    """What the mended manifest will say is not known, and an entry of `a`'s
    own is read before it (TCW-218 review round 1)."""
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    a = m6_layout(tmp_path, overruled=True)
    folder = tmp_path / "ws/m/.tcw"
    good = (folder / "tcw-manifest.yaml").read_text(encoding="utf-8")
    (folder / "tcw-manifest.local.yaml").write_text(good, encoding="utf-8")
    (folder / damaged).write_text(BROKEN["an unknown key"], encoding="utf-8")
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done.err
    written = yaml.safe_load((a / ".tcw/tcw-manifest.yaml").read_text())
    assert written["projects"] == {"x": {"path": "../x"}}
    (folder / damaged).write_text(good, encoding="utf-8")
    forget_registries()
    path = tcw(["project", "path", "x"], a)
    assert (path.code, path.out.strip()) == (0, str((tmp_path / "ws/x").resolve())), path.err


def test_m6_still_leaves_an_entry_out_when_nothing_overrules_the_search(tcw, tmp_path):
    a = m6_layout(tmp_path, overruled=False)
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done.err
    assert not (a / ".tcw/tcw-manifest.yaml").exists()
    assert "A12" not in done.err


def test_m6_leaves_an_entry_out_that_an_ancestors_manifest_agrees_with(tcw, tmp_path):
    """An entry in `m`'s manifest naming the folder the search finds decides
    the same folder, so M6 still leaves `a`'s own entry out."""
    a = m6_layout(tmp_path, overruled=False)
    write_manifest(tmp_path / "ws/m", {"x": "../x"})
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done.err
    assert not (a / ".tcw/tcw-manifest.yaml").exists()
    assert "A12" not in done.err


# ── Criterion 5a: conflicting copies, whatever the read order ───────────────

def copies_layout(tmp_path: Path, parents: list[str], kid_places: str) -> dict:
    """Reproduction 1 with a 4.0 child `kid` of `m` (it names `m` as its
    parent and `m` lists it): `g`'s manifest places `x` at `far/x`, `kid`'s
    at `kid_places`; a 4.0 `x` at `far/x` and at `other/x`. `m`'s parents
    are `parents`, and `g` lists `m` as its child, so a command run in `g`
    reads `kid` too."""
    ws = tmp_path / "ws"
    m = proj4(ws / "m", "m", parents=parents, children=["kid"])
    g = proj4(ws / "g", "g", parents=[], children=["m"])
    write_manifest(g, {"x": "../../far/x"})
    kid = proj4(ws / "kid", "kid", parents=["m"], children=[])
    write_manifest(kid, {"x": kid_places})
    far = proj4(tmp_path / "far/x", "x", parents=[], children=[])
    other = proj4(tmp_path / "other/x", "x", parents=[], children=[])
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    return {"a": a, "m": m, "g": g, "kid": kid, "far": far, "other": other}


def test_tcw_4s_answer_depends_on_the_read_order_in_this_fixture(tmp_path):
    """The premise of B20: in the fixture below, which folder TCW 4 gives
    for `x`, asked from `m`, depends on which of `g` and `kid` the command
    read first."""
    p = copies_layout(tmp_path, ["x", "g"], "../../other/x")
    assert tcw4_answer(p["g"], "x", p["m"]) == p["far"]
    assert tcw4_answer(p["kid"], "x", p["m"]) == p["other"]


def _assert_b20(found, p: dict) -> None:
    """The one B20 the fixture gives: both folders and both manifests named,
    `x` not placed, and no B5 in its place."""
    assert codes(found) == ["B20"], found.blockers
    blocker = found.blockers[0]
    first = (p["g"] / ".tcw/tcw-manifest.yaml", p["far"])
    second = (p["kid"] / ".tcw/tcw-manifest.yaml", p["other"])
    for manifest, folder in (first, second):
        assert f"at {folder.as_posix()} by {manifest.as_posix()}" in blocker.why
    assert "depends on the order it reads them" in blocker.why
    assert blocker.fix == (f"add an entry for 'x' to .tcw/tcw-manifest.yaml in {p['m'].as_posix()} "
                           f"(or remove one of the two), then run 'tcw migrate' again")
    assert found.member("x", "t", "f") is None
    assert codes(found) == ["B20"]


@pytest.mark.parametrize("parents", [["x", "g"], ["g", "x"]])
@pytest.mark.parametrize("first", ["g", "kid"])
def test_conflicting_copies_across_read_orders_block(tmp_path, parents, first):
    p = copies_layout(tmp_path, parents, "../../other/x")
    found = family_of(p["a"])
    found.quiet(first)
    found.quiet("g" if first == "kid" else "kid")
    _assert_b20(found, p)


def test_copies_the_two_manifests_agree_on_do_not_block(tmp_path):
    p = copies_layout(tmp_path, ["g", "x"], "../../far/x")
    found = family_of(p["a"])
    member = found.member("x", "t", "f")
    assert found.blockers == []
    assert member is not None and member.folder == p["far"]


# ── TCW-264: the search's answer and a manifest read later ──────────────────

def parents_in_order(tmp_path: Path, parents: list[str], **entries: str) -> Path:
    """`a`, 3.x, whose parent `m` names `parents`: `x`, which the search from
    `m` finds at `ws/x`, and projects whose manifests have an entry for `x`
    (`entries`)."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=parents, children=[])
    for holder, entry in entries.items():
        proj4(ws / holder, holder, parents=[], children=[])
        write_manifest(ws / holder, {"x": entry})
    for folder in (ws / "x", tmp_path / "far/x"):
        proj4(folder, "x", parents=[], children=[])
    return proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)


@pytest.mark.parametrize("entry", ["../../far/x", "../../gone/x"])
@pytest.mark.parametrize("order", (["x", "g"], ["g", "x"]))
def test_a_search_s_answer_is_checked_against_a_manifest_read_later(tmp_path, order, entry):
    """TCW 4 refuses to choose whichever it reads first, also when the folder
    of the entry is not there, so the run stops in both orders (TCW-264)."""
    a = parents_in_order(tmp_path, order, g=entry)
    (blocker,) = walked(a).blockers
    assert blocker.code == "B20"
    assert "is found at" in blocker.why and entry.removeprefix("../../") in blocker.why
    write_manifest(tmp_path / "ws/m", {"x": "../x"})        # what the line asks for
    assert walked(a).blockers == []


@pytest.mark.parametrize("order", (["x", "g"], ["g", "x"]))
def test_two_that_the_search_finds_are_checked_against_a_manifest_read_later(tmp_path, order):
    """The manifest agrees with one of them; TCW 4 refuses all the same."""
    a = parents_in_order(tmp_path, order, g="../x")
    proj4(tmp_path / "ws/x-again", "x", parents=[], children=[])
    assert codes(walked(a)) == ["B20"]


def test_of_two_manifests_read_later_the_first_tcw_4_consults_decides(tcw, tmp_path):
    """The last parent is consulted first, and agrees with the search."""
    a = parents_in_order(tmp_path, ["x", "g", "k"], g="../../gone/x", k="../x")
    for words in (["migrate", "--no-jira"], ["validate"]):
        done = tcw(words, a)
        assert done.code == 0, done


def child_that_searches(tmp_path: Path, order: tuple[str, ...], *, entry: str = "") -> Path:
    """`ws`, 3.x, has the children `three` and `four`. `four` names `one`,
    which the search finds beside it (`deep/one`). `three`, below `four`,
    has a manifest that places `one` at `copy/one`. `entry`: `ws`'s own line
    for `one`."""
    proj4(tmp_path / "ws/three", "three", parents=["ws", "four"], children=[])
    write_manifest(tmp_path / "ws/three", {"one": "../../copy/one", "four": "../../deep/four"})
    proj4(tmp_path / "deep/four", "four", parents=["ws"], children=["one"])
    for folder in ("deep/one", "copy/one"):
        proj4(tmp_path / folder, "one", parents=["four"], children=[])
    places = {"three": "three", "four": "../deep/four"}
    lines = "".join(f"    {name}: {places[name]}\n" for name in order)
    return proj3(tmp_path / "ws", f"id: ws\nprojects:\n  children:\n{lines}{entry}", git=False)


ORDERS = pytest.mark.parametrize("order", [("three", "four"), ("four", "three")])


@ORDERS
def test_the_order_of_the_children_does_not_decide_about_the_search(tcw, tmp_path, order):
    """The layout of the report. TCW 4 refuses to choose in both orders."""
    ws = child_that_searches(tmp_path, order)
    done = tcw(["migrate", "--no-jira"], ws)
    assert done.code == 3 and done.err.count("B20") == 1 and "is found at" in done.err, done
    write_manifest(tmp_path / "deep/four", {"one": "../one"})       # as the line asks
    done = tcw(["migrate", "--no-jira"], ws)
    assert done.code == 0, done


@pytest.mark.parametrize("order", (["x", "g"], ["g", "x"]))
def test_a_caller_that_sets_the_blockers_back_is_told_again(tmp_path, order):
    """A conversion run again does so, and then reads the project. In the
    first order the conflict is known only after the search answered."""
    found = walked(parents_in_order(tmp_path, order, g="../../far/x"))
    found.blockers = []
    assert found.member("x", "t", "f") is None and codes(found) == ["B20"]


@ORDERS
def test_an_entry_for_a_folder_that_is_not_there_disagrees_with_the_search_too(tmp_path, order):
    ws = child_that_searches(tmp_path, order)
    write_manifest(ws / "three", {"one": "../../gone/one", "four": "../../deep/four"})
    assert codes(walked(ws)) == ["B20"]


@pytest.mark.parametrize("order", [("three", "four", "mid"), ("four", "three", "mid"),
                                   ("mid", "three", "four")])
def test_the_first_entry_tcw_4_consults_is_the_one_compared(tcw, tmp_path, order):
    """`mid`, a parent of `four`, agrees with the search and is consulted
    before `three`, below it, whose entry names a folder that is not there.
    TCW 4 reads all three before it asks for `one`."""
    ws = tmp_path / "ws"
    child_that_searches(tmp_path, ("four", "three"))
    write_manifest(ws / "three", {"one": "../../gone/one", "four": "../../deep/four"})
    proj4(ws / "mid", "mid", parents=["ws"], children=[])
    write_manifest(ws / "mid", {"one": "../../deep/one"})
    proj4(tmp_path / "deep/four", "four", parents=["ws", "mid"], children=["one"])
    places = {"three": "three", "four": "../deep/four", "mid": "mid"}
    proj3(ws, "id: ws\nprojects:\n  children:\n"
          + "".join(f"    {name}: {places[name]}\n" for name in order), git=False)
    for words in (["migrate", "--no-jira"], ["validate"]):
        done = tcw(words, ws)
        assert done.code == 0, done


@ORDERS
def test_the_entry_this_run_writes_can_settle_it(tcw, tmp_path, order):
    """TCW 4 reads the manifest of `ws`, a parent of `four`, before that of
    `three`, and finds there what the search finds."""
    ws = child_that_searches(tmp_path, order, entry="    one: ../deep/one\n")
    done = tcw(["migrate", "--no-jira"], ws)
    assert done.code == 0, done
    forget_registries()
    registry = FsProjectRegistry.open(tmp_path / "deep/four")
    assert registry.project_folder("one", tmp_path / "deep/four") == (tmp_path / "deep/one").resolve()
    done = tcw(["validate"], ws)
    assert "is found at" not in done.out + done.err, done


@ORDERS
@pytest.mark.parametrize("other", ["copy", "gone"])
def test_an_entry_is_written_where_a_manifest_disagrees_with_the_search(
        tcw, tmp_path, order, other):
    """The search from `ws` finds `one` too. This run still writes an entry
    for it, since `three` says otherwise, and TCW 4 reads that entry first."""
    ws = tmp_path / "ws"
    proj4(ws / "three", "three", parents=["ws", "four"], children=[])
    write_manifest(ws / "three", {"one": f"../../{other}/one", "four": "../../four"})
    proj4(tmp_path / "four", "four", parents=["ws"], children=["one"])
    for folder in ("one", "copy/one"):
        proj4(tmp_path / folder, "one", parents=["four", "ws"], children=[])
    places = {"three": "three", "four": "../four"}
    lines = "".join(f"    {name}: {places[name]}\n" for name in order)
    proj3(ws, f"id: ws\nprojects:\n  children:\n{lines}    one: ../one\n", git=False)
    assert migrated_entries(tcw, ws)["one"] == {"path": "../one"}


@pytest.mark.parametrize("order", [("far", "near"), ("near", "far")])
def test_a_conflict_tcw_4_does_not_meet_leaves_the_project_where_it_was_found(
        tcw, tmp_path, order):
    """`near` and `far` name the parent `x`, which only `near` finds. The
    parent of `x` places it elsewhere. TCW 4 does not ask `ws`'s children for
    their parents, so the search's answer stands in both orders."""
    ws = tmp_path / "ws"
    places = {"far": "elsewhere/far", "near": "deep/near"}
    for name, folder in places.items():
        proj4(tmp_path / folder, name, parents=["ws", "x"], children=[])
    proj4(tmp_path / "deep/x", "x", parents=["p"], children=[])
    proj4(tmp_path / "alt/x", "x", parents=[], children=[])
    proj4(tmp_path / "deep/p", "p", parents=[], children=[])
    write_manifest(tmp_path / "deep/p", {"x": "../../alt/x"})
    lines = "".join(f"    {name}: ../{places[name]}\n" for name in order)
    proj3(ws, f"id: ws\nprojects:\n  children:\n{lines}taxonomy:\n  extends:\n  - x\n", git=False)
    assert migrated_entries(tcw, ws)["x"] == {"path": "../deep/x"}


@pytest.mark.parametrize("order", [("near", "third"), ("third", "near")])
def test_the_manifest_that_disagrees_may_be_read_before_or_after(tcw, tmp_path, order):
    """As above, where `third` leads to the manifest of `q`, before `near`
    asks for `x` or after."""
    ws = tmp_path / "ws"
    places = {"near": "deep/near", "third": "elsewhere/third"}
    proj4(tmp_path / "deep/near", "near", parents=["ws", "x"], children=[])
    proj4(tmp_path / "elsewhere/third", "third", parents=["ws", "q"], children=[])
    write_manifest(tmp_path / "elsewhere/third", {"q": "../../up/q"})
    proj4(tmp_path / "up/u", "u", parents=["q"], children=[])
    proj4(tmp_path / "up/q", "q", parents=[], children=[])
    write_manifest(tmp_path / "up/q", {"x": "../../alt/x"})
    for folder in ("deep/x", "alt/x"):
        proj4(tmp_path / folder, "x", parents=[], children=[])
    lines = "".join(f"    {name}: ../{places[name]}\n" for name in order)
    proj3(ws, f"id: ws\nprojects:\n  parent:\n    u: ../up/u\n  children:\n{lines}"
              "taxonomy:\n  extends:\n  - x\n", git=False)
    assert migrated_entries(tcw, ws)["x"] == {"path": "../deep/x"}


@pytest.mark.parametrize("kid", [True, False])
@pytest.mark.parametrize("kid_s", [{}, {"g": "../../deep/g"}], ids=["no entry", "entry"])
def test_the_parents_are_asked_before_the_children(tcw, tmp_path, kid, kid_s):
    """TCW 4 reaches `m` through `cc` and `bb`, and the manifest of `bb`
    answers for `g`, so it never searches. The child `kid` names `m` too."""
    ws = tmp_path / "ws"
    proj4(tmp_path / "up/cc", "cc", parents=["bb"], children=[])
    proj4(tmp_path / "up/bb", "bb", parents=["m"], children=[])
    write_manifest(tmp_path / "up/bb", {"m": "../../deep/m", "g": "../../deep/g"})
    proj4(tmp_path / "deep/m", "m", parents=["g", "r"], children=[])
    proj4(tmp_path / "deep/g", "g", parents=[], children=[])
    proj4(tmp_path / "deep/r", "r", parents=[], children=[])
    write_manifest(tmp_path / "deep/r", {"g": "../../gone/g"})
    child = ""
    if kid:
        proj4(ws / "kid", "kid", parents=["ws", "m"], children=[])
        write_manifest(ws / "kid", {"m": "../../deep/m", **kid_s})
        child = "  children:\n    kid: kid\n"
    proj3(ws, "id: ws\nprojects:\n  parent:\n    cc: ../up/cc\n" + child, git=False)
    assert "g" not in migrated_entries(tcw, ws)


@pytest.mark.parametrize("parents, code", [(["g", "r"], 0), (["r", "g"], 3)])
def test_an_ancestor_is_answered_by_what_was_read_when_it_asked(tcw, tmp_path, parents, code):
    """`ws` has its own entry for `g`. TCW 4 takes it when `a` asks for `g`
    before it has read `r`, which places `g` elsewhere and is nearer to `a`."""
    ws = tmp_path / "ws"
    proj4(tmp_path / "deep/a", "a", parents=parents, children=[])
    proj4(tmp_path / "deep/r", "r", parents=[], children=[])
    write_manifest(tmp_path / "deep/r", {"g": "../../copy/g"})
    for folder in ("deep/g", "copy/g"):
        proj4(tmp_path / folder, "g", parents=[], children=[])
    proj3(ws, "id: ws\nprojects:\n  parent:\n    a: ../deep/a\n    g: ../deep/g\n", git=False)
    if code:
        done = tcw(["migrate", "--no-jira"], ws)
        assert done.code == code and "B20" in done.err, done
    else:
        assert migrated_entries(tcw, ws)["g"] == {"path": "../deep/g"}


@pytest.mark.parametrize("parents", [["g", "r"], ["r", "g"]])
def test_an_own_entry_that_the_search_disagrees_with_settles_nothing(tcw, tmp_path, parents):
    """`ws` places `g` where `r` does, and the search from `a` finds another
    copy. TCW 4 reads the entry of `ws` and refuses to choose."""
    ws = tmp_path / "ws"
    proj4(tmp_path / "deep/a", "a", parents=parents, children=[])
    proj4(tmp_path / "deep/r", "r", parents=[], children=[])
    write_manifest(tmp_path / "deep/r", {"g": "../../copy/g"})
    for folder in ("deep/g", "copy/g"):
        proj4(tmp_path / folder, "g", parents=[], children=[])
    proj3(ws, "id: ws\nprojects:\n  parent:\n    a: ../deep/a\n    g: ../copy/g\n", git=False)
    done = tcw(["migrate", "--no-jira"], ws)
    assert done.code == 3 and "B20" in done.err, done


@pytest.mark.parametrize("via, code", [("upstream", 0), ("parent", 3)])
@pytest.mark.parametrize("other", ["gone", "copy"])
def test_the_entry_for_a_project_an_extends_names_settles_it_too(
        tcw, tmp_path, via, code, other):
    """`extends` makes `g` a parent with an entry of its own, unless a
    `parent` passes it on already. `u` leads to `a`, which names `g`."""
    ws = tmp_path / "ws"
    proj4(ws / "kid", "kid", parents=["ws", "a"], children=[])
    write_manifest(ws / "kid", {"a": "../../deep/a"})
    proj4(tmp_path / "up/u", "u", parents=["a"], children=[])
    write_manifest(tmp_path / "up/u", {"a": "../../deep/a"})
    proj4(tmp_path / "deep/a", "a", parents=["g", "r"], children=[])
    proj4(tmp_path / "deep/r", "r", parents=[], children=[])
    write_manifest(tmp_path / "deep/r", {"g": f"../../{other}/g"})
    for folder in ("deep/g", "copy/g"):
        proj4(tmp_path / folder, "g", parents=[], children=[])
    proj3(ws, f"id: ws\nprojects:\n  children:\n    kid: kid\n  {via}:\n    u: ../up/u\n"
              "taxonomy:\n  extends:\n  - g\n", git=False)
    if code:
        done = tcw(["migrate", "--no-jira"], ws)
        assert done.code == code and "B20" in done.err, done
    else:
        assert migrated_entries(tcw, ws)["g"] == {"path": "../deep/g"}


@pytest.mark.parametrize("kid", [True, False])
def test_a_child_s_entry_that_agrees_does_not_settle_an_ancestor_s_search(tmp_path, kid):
    """`m`, a parent of `ws`, names `g`, which the search finds and `q`, the
    other parent, places elsewhere. TCW 4 has not read the child `kid` when
    it asks, so the entry there changes nothing."""
    ws = tmp_path / "ws"
    proj4(tmp_path / "deep/m", "m", parents=["g"], children=[])
    proj4(tmp_path / "deep/g", "g", parents=["q"], children=[])
    proj4(tmp_path / "deep/q", "q", parents=[], children=[])
    write_manifest(tmp_path / "deep/q", {"g": "../../gone/g"})
    child = ""
    if kid:
        proj4(ws / "kid", "kid", parents=["ws"], children=[])
        write_manifest(ws / "kid", {"g": "../../deep/g"})
        child = "  children:\n    kid: kid\n"
    proj3(ws, "id: ws\nprojects:\n  parent:\n    m: ../deep/m\n    q: ../deep/q\n" + child, git=False)
    assert codes(walked(ws)) == ["B20"]


@ORDERS
def test_an_entry_this_run_writes_settles_nothing_when_it_is_read_later(tmp_path, order):
    """TCW 4 reads the manifest of `mid`, the nearer parent, before that of
    `ws`."""
    ws = child_that_searches(tmp_path, order, entry="    one: ../deep/one\n    mid: mid\n")
    proj4(ws / "mid", "mid", parents=["ws"], children=[])
    write_manifest(ws / "mid", {"one": "../../copy/one"})
    proj4(tmp_path / "deep/four", "four", parents=["ws", "mid"], children=["one"])
    assert codes(walked(ws)) == ["B20"]


@ORDERS
def test_the_entry_this_run_writes_does_not_settle_between_two_that_the_search_finds(
        tmp_path, order):
    """The search from `four` also finds the copy that `three` names. TCW 4
    takes what `ws` says, and refuses since the search finds another too."""
    ws = child_that_searches(tmp_path, order, entry="    one: ../deep/one\n")
    proj4(tmp_path / "deep/again", "one", parents=["four"], children=[])
    write_manifest(ws / "three", {"one": "../../deep/again", "four": "../../deep/four"})
    assert codes(walked(ws)) == ["B20"]


def parent_that_searches(tmp_path: Path, *, names_holder: str) -> Path:
    """`a`, 3.x, has the parent `m`, whose parent `top` the search finds beside
    it. `h`, also below `m`, has a manifest that places `top` elsewhere, and is
    named by `a`'s 3.x child `kid` (`names_holder` "kid"), or is `a`'s child."""
    ws = tmp_path / "ws"
    proj4(tmp_path / "deep/m", "m", parents=["top"], children=[])
    for folder in ("deep/top", "copy/top"):
        proj4(tmp_path / folder, "top", parents=[], children=[])
    proj4(tmp_path / "far/h", "h", parents=["m"], children=[])
    write_manifest(tmp_path / "far/h", {"m": "../../deep/m", "top": "../../copy/top"})
    proj3(ws / "kid", "id: kid\nprojects:\n  parent:\n    a: ../a\n    h: ../../far/h\n", git=False)
    child = "kid: ../kid" if names_holder == "kid" else "h: ../../far/h"
    return proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../../deep/m\n"
                           f"  children:\n    {child}\n", git=False)


def test_a_manifest_that_tcw_4_does_not_read_is_no_disagreement(tcw, tmp_path):
    """TCW 4 follows the children of `a`, not the other parents of a child."""
    a = parent_that_searches(tmp_path, names_holder="kid")
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done
    done = tcw(["validate"], a)             # it names `kid`, which is still 3.x
    assert "is found at" not in done.out + done.err, done


def test_a_manifest_that_tcw_4_does_not_read_is_none_when_it_is_read_first(tmp_path):
    """The same with `m` one step further up, so that `h` is read before
    anything is asked from `m`."""
    parent_that_searches(tmp_path, names_holder="kid")
    ws = tmp_path / "ws"
    proj3(ws / "p", "id: p\nprojects:\n  parent:\n    m: ../../deep/m\n", git=False)
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    p: ../p\n"
                        "  children:\n    kid: ../kid\n", git=False)
    found = walked(a)
    assert found.blockers == []
    assert found.place("top").folder == (tmp_path / "deep/top").resolve()


def test_a_manifest_that_tcw_4_does_not_read_does_not_hide_one_that_it_does(tmp_path):
    """`h`, not read, agrees with the search. `sub`, further below `m`, is
    read and names a folder that is not there."""
    a = parent_that_searches(tmp_path, names_holder="kid")
    write_manifest(tmp_path / "far/h", {"m": "../../deep/m", "top": "../../deep/top"})
    proj4(tmp_path / "ws/sub", "sub", parents=["a"], children=[])
    write_manifest(tmp_path / "ws/sub", {"top": "../../gone/top"})
    proj3(a, "id: a\nprojects:\n  parent:\n    m: ../../deep/m\n"
             "  children:\n    kid: ../kid\n    sub: ../sub\n", git=False)
    assert codes(walked(a)) == ["B20"]


def test_a_manifest_that_tcw_4_does_read_is_a_disagreement(tmp_path):
    assert codes(walked(parent_that_searches(tmp_path, names_holder="a"))) == ["B20"]


@ORDERS
def test_a_3x_copy_the_search_finds_is_no_disagreement_in_either_order(tmp_path, order):
    ws = child_that_searches(tmp_path, order)
    (tmp_path / "deep/one/.tcw/tcw-config.yaml").unlink()
    (tmp_path / "deep/one/.tcw").rmdir()
    proj3(tmp_path / "deep/one", "id: one\n", git=False)
    assert walked(ws).blockers == []


def test_two_copies_of_a_project_are_asked_apart(tmp_path):
    """`p` and `q` each have their own copy of `d`, and each copy its own `x`
    beside it. What one copy is told does not stand for the other."""
    ws = tmp_path / "ws"
    for name, place in (("p", "one"), ("q", "two")):
        proj4(ws / name, name, parents=["d"], children=[])
        write_manifest(ws / name, {"d": f"../../{place}/d"})
        proj4(tmp_path / place / "d", "d", parents=["x"], children=[])
        proj4(tmp_path / place / "x", "x", parents=[], children=[])
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    p: ../p\n    q: ../q\n", git=False)
    found = walked(a)
    told = {answer.folder for (named, asker, _), answer in found.answers.items()
            if (named, asker) == ("x", "d")}
    assert told == {(tmp_path / place / "x").resolve() for place in ("one", "two")}


def test_what_only_another_copy_is_asked_stops_nothing(tcw, tmp_path):
    """`a`'s parent `d` is at `one/d`; its child `kid` has the parent `d` at
    `two/d`. There the search for `x` and `kid`'s manifest disagree, but TCW 4
    does not go up from a child, so it never asks."""
    ws = tmp_path / "ws"
    for place in ("one", "two"):
        proj4(tmp_path / place / "d", "d", parents=["x"], children=[])
        proj4(tmp_path / place / "x", "x", parents=[], children=[])
    proj4(ws / "kid", "kid", parents=["a", "d"], children=[])
    write_manifest(ws / "kid", {"d": "../../two/d", "x": "../../one/x"})
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    d: ../../one/d\n"
                        "  children:\n    kid: ../kid\n", git=False)
    assert walked(a).blockers == []
    for words in (["migrate", "--no-jira"], ["validate"]):
        done = tcw(words, a)
        assert done.code == 0, done


def test_a_project_is_read_in_the_folder_where_it_is_placed(tmp_path):
    """`m`'s walk up reads the copy of `x` that `m` names; `a`'s own entry
    names another, and its links are the ones that count."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["x"], children=[])
    proj4(ws / "x", "x", parents=["y"], children=[])
    proj4(ws / "y", "y", parents=[], children=[])
    proj4(tmp_path / "far/x", "x", parents=[], children=[])
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n    x: ../../far/x\n",
              git=False)
    found = walked(a)
    assert found.member("x", "t", "f").folder == (tmp_path / "far/x").resolve()


@pytest.mark.parametrize("order", [("one", "two"), ("two", "one")])
def test_the_same_manifests_are_named_whichever_is_read_first(tmp_path, order):
    """`one` and `two` place `z` in one folder, `three` in another. The line names
    the manifests of `one` and `three`."""
    ws = tmp_path / "ws"
    proj4(tmp_path / "deep/m", "m", parents=["a", "z"], children=[])
    for folder in ("here/z", "there/z"):
        proj4(tmp_path / folder, "z", parents=[], children=[])
    for name, place in (("one", "here"), ("two", "here"), ("three", "there")):
        proj4(ws / name, name, parents=["m"], children=[])
        write_manifest(ws / name, {"z": f"../../{place}/z", "m": "../../deep/m"})
    lines = "".join(f"    {name}: ../{name}\n" for name in ("m", *order, "three"))
    a = proj3(ws / "a", "id: a\nprojects:\n  children:\n"
              + lines.replace("../m", "../../deep/m"), git=False)
    (blocker,) = walked(a).blockers
    assert "ws/one/.tcw" in blocker.why and "ws/three/.tcw" in blocker.why
    assert "ws/two/.tcw" not in blocker.why


def test_b20_comes_back_after_the_blockers_are_set_back(tmp_path):
    """A conversion run again sets `blockers` back to an earlier list
    (TCW-165's rounds do); the next walk records B20 again."""
    p = copies_layout(tmp_path, ["x", "g"], "../../other/x")
    found = family_of(p["a"])
    found._walk_to("\0")
    assert codes(found) == ["B20"]
    found.blockers[:] = []
    found._walk_to("\0")
    _assert_b20(found, p)


# ── Review round 1, defect A: a parent read earlier is still climbed ───────

def test_a_parent_read_earlier_still_has_its_own_parents_read(tmp_path):
    """`m` names parents `p` and `x`; `p`'s parent `g` has the only entry for
    `x`. TCW 4 climbs `p` to `g` before it asks for `x`, however `p` came to
    be read; so does migrate when `p` was read first by another reading."""
    ws = tmp_path / "ws"
    m = proj4(ws / "m", "m", parents=["p", "x"], children=[])
    proj4(ws / "p", "p", parents=["g"], children=[])
    g = proj4(ws / "g", "g", parents=[], children=[])
    write_manifest(g, {"x": "../../far/x"})
    far = proj4(tmp_path / "far/x", "x", parents=[], children=[])
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n    p: ../p\n",
              git=False)
    assert tcw4_answer(m, "x", m) == far
    found = family_of(a)
    assert found.quiet("p") is not None
    member = found.member("x", "t", "f")
    assert found.blockers == []
    assert member is not None and member.folder == far


# ── Review round 1, defect B: B20 comes back for a placement kept ──────────

@pytest.mark.parametrize("reading", ["member", "quiet"])
def test_b20_comes_back_when_a_kept_conflict_is_read_again(tmp_path, reading):
    """After `blockers` is set back, a reading that finds `x` already placed
    as a conflict, with no walk to run, records B20 again rather than
    returning None with nothing said."""
    p = copies_layout(tmp_path, ["x", "g"], "../../other/x")
    found = family_of(p["a"])
    found._walk_to("\0")
    assert codes(found) == ["B20"]
    found.blockers[:] = []
    if reading == "member":
        assert found.member("x", "t", "f") is None
    else:
        assert found.quiet("x") is None
    assert codes(found) == ["B20"]
    _assert_b20(found, p)


# ── Review round 1, `_in_passing`: what TCW 4 moves on through ─────────────

def test_in_passing_moves_on_only_through_a_migrated_holder(tmp_path):
    """`m` (4.0, parent `x`) names `q` and `r` in its manifest; `q` is still
    3.x and its manifest places `x` at `one/x`; `r` is 4.0 and its manifest
    places `x` at `two/x`. Nothing else finds `x`. TCW 4 moves on only
    through `r`, a project it can read, so it gives `two/x`."""
    ws = tmp_path / "ws"
    m = proj4(ws / "m", "m", parents=["x"], children=[])
    write_manifest(m, {"q": "../../q", "r": "../../r"})
    q = proj3(tmp_path / "q", "id: q\n", git=False)
    write_manifest(q, {"x": "../one/x"})
    r = proj4(tmp_path / "r", "r", parents=[], children=[])
    write_manifest(r, {"x": "../two/x"})
    proj4(tmp_path / "one/x", "x", parents=[], children=[])
    two = proj4(tmp_path / "two/x", "x", parents=[], children=[])
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    assert tcw4_answer(m, "x", m) == two
    found = family_of(a)
    member = found.member("x", "t", "f")
    assert found.blockers == []
    assert member is not None and member.folder == two


def test_in_passing_follows_the_shared_entry_too(tmp_path):
    """`m`'s personal manifest places `r` at a folder not on this machine,
    its shared one at `r`, whose manifest places `x` at `far/x`. TCW 4 reads
    both manifests in passing, so it moves on through the shared entry's
    folder and gives `far/x`."""
    ws = tmp_path / "ws"
    m = proj4(ws / "m", "m", parents=["x"], children=[])
    write_manifest(m, {"r": "../../gone/r"}, local=True)
    write_manifest(m, {"r": "../../r"})
    r = proj4(tmp_path / "r", "r", parents=[], children=[])
    write_manifest(r, {"x": "../far/x"})
    far = proj4(tmp_path / "far/x", "x", parents=[], children=[])
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    assert tcw4_answer(m, "x", m) == far
    found = family_of(a)
    member = found.member("x", "t", "f")
    assert found.blockers == []
    assert member is not None and member.folder == far


def test_in_passing_a_shared_entry_that_finds_it_beats_a_personal_one_that_does_not(
        tmp_path):
    """`r`, reached in passing, places `x` in its personal manifest at a
    folder not on this machine and in its shared one at `far/x`. TCW 4
    takes the first entry that finds the folder, so `far/x`."""
    ws = tmp_path / "ws"
    m = proj4(ws / "m", "m", parents=["x"], children=[])
    write_manifest(m, {"r": "../../r"})
    r = proj4(tmp_path / "r", "r", parents=[], children=[])
    write_manifest(r, {"x": "../gone/x"}, local=True)
    write_manifest(r, {"x": "../far/x"})
    far = proj4(tmp_path / "far/x", "x", parents=[], children=[])
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    assert tcw4_answer(m, "x", m) == far
    found = family_of(a)
    member = found.member("x", "t", "f")
    assert found.blockers == []
    assert member is not None and member.folder == far


# ── TCW-218: a manifest TCW 4 does not use ───────────────────────────────────

BROKEN = {
    "not YAML": "tcw-version: 4.0.0\nprojects: [\n",
    "a key twice": "tcw-version: 4.0.0\nprojects: {}\nprojects: {}\n",
    "an unknown key": "tcw-version: 4.0.0\nprojects:\n  x:\n    path: ../../far/x\n    oops: 1\n",
}


def manifests_layout(tmp_path: Path, *, shared: str | None, personal: str | None,
                     on: str) -> tuple[Path, Path, Path, Path]:
    """`ws/a` (3.x) names the 4.0 `ws/m`, whose parents are `g` and `x`. The
    manifests of `on` (`m` or its parent `g`) place `x`: the shared one at
    `far/x`, the personal one at `other/x`, each unless a text is given for
    it. Returns `a`, `m` and the two folders."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["g", "x"], children=[])
    proj4(ws / "g", "g", parents=[], children=[])
    far = proj4(tmp_path / "far/x", "x", parents=[], children=[])
    other = proj4(tmp_path / "other/x", "x", parents=[], children=[])
    folder = ws / on / ".tcw"
    for name, text, where in (("tcw-manifest.yaml", shared, "../../far/x"),
                              ("tcw-manifest.local.yaml", personal, "../../other/x")):
        (folder / name).write_text(
            text if text is not None
            else f"tcw-version: 4.0.0\nprojects:\n  x:\n    path: {where}\n",
            encoding="utf-8")
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    return a, (ws / "m").resolve(), far, other


@pytest.mark.parametrize("on", ["m", "g"])
@pytest.mark.parametrize("broken", ["shared", "personal"])
@pytest.mark.parametrize("text", BROKEN.values(), ids=BROKEN)
def test_a_manifest_with_a_problem_stops_the_run(tmp_path, monkeypatch, on, broken, text):
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    a, m, _, _ = manifests_layout(
        tmp_path, on=on, shared=text if broken == "shared" else None,
        personal=text if broken == "personal" else None)
    file = {"shared": "tcw-manifest.yaml", "personal": "tcw-manifest.local.yaml"}[broken]
    with pytest.raises(ProjectGraphError, match=file.replace(".", r"\.")):
        tcw4_answer(m, "x", m)
    found = family_of(a)
    assert found.member("x", "t", "f") is None
    (blocker,) = found.blockers
    assert blocker.code == "B5" and Path(blocker.where).name == file, blocker
    assert Path(blocker.where).parent.parent.name == on, blocker
    assert blocker.why.endswith("it is not known where the projects are that 'm' names")


def test_the_stop_comes_back_after_the_blockers_are_set_back(tmp_path, monkeypatch):
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    a, *_ = manifests_layout(tmp_path, on="m", shared=BROKEN["not YAML"], personal=None)
    found = family_of(a)
    assert found.member("x", "t", "f") is None
    found.blockers[:] = []
    assert found.member("x", "t", "f") is None
    assert codes(found) == ["B5"]


@pytest.mark.parametrize("skipped", [False, True])
def test_a_run_without_personal_files_reads_no_personal_manifest(
        tmp_path, monkeypatch, skipped):
    a, m, far, other = manifests_layout(tmp_path, on="m", shared=None, personal=None)
    if skipped:
        monkeypatch.setenv("TCW_NO_PERSONAL_CONFIG", "1")
    else:
        monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    expected = far if skipped else other
    assert tcw4_answer(m, "x", m) == expected
    found = family_of(a)
    assert found.member("x", "t", "f").folder == expected
    assert found.blockers == []


def test_a_problem_in_a_manifest_reached_in_passing_is_passed_over(tmp_path):
    """`m`'s manifest places `one` and `two`, which `m` does not name; only
    theirs place `x`. `one`'s has a problem, so `two`'s decides."""
    ws = tmp_path / "ws"
    m = proj4(ws / "m", "m", parents=["x"], children=[])
    one = proj4(tmp_path / "p/one", "one", parents=[], children=[])
    two = proj4(tmp_path / "p/two", "two", parents=[], children=[])
    far = proj4(tmp_path / "far/x", "x", parents=[], children=[])
    write_manifest(m, {"one": "../../p/one", "two": "../../p/two"})
    (one / ".tcw/tcw-manifest.yaml").write_text(BROKEN["an unknown key"], encoding="utf-8")
    write_manifest(two, {"x": "../../far/x"})
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    assert tcw4_answer(m, "x", m) == far
    found = family_of(a)
    assert found.member("x", "t", "f").folder == far
    assert found.blockers == []


def test_the_entries_a_personal_manifest_has_are_seen_without_personal_files(
        tmp_path, monkeypatch):
    """`clone_entries` is about to write there, so it asks the file itself."""
    _, m, *_ = manifests_layout(tmp_path, on="m", shared=None, personal=None)
    monkeypatch.setenv("TCW_NO_PERSONAL_CONFIG", "1")
    assert personal_entries(m, None) == ({"x"}, None)


# ── TCW-261: a manifest entry TCW 4 refuses ──────────────────────────────────

def entry_layout(tmp_path: Path, *, on: str, entry: str, beside: bool = False,
                 personal: bool = False) -> tuple[Path, Path]:
    """`ws/a` (3.x) names the 4.0 `ws/m`, whose parents are `g` and `x`. The
    manifest of `on` places `x` at `entry`; a 4.0 `x` is at `far/x`, and at
    `ws/x`, where the search finds it, when `beside`. Returns `a` and `m`."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["g", "x"], children=[])
    proj4(ws / "g", "g", parents=[], children=[])
    proj4(tmp_path / "far/x", "x", parents=[], children=[])
    proj4(tmp_path / "far/other", "other", parents=[], children=[])
    proj3(tmp_path / "far/old", "id: x\n", git=False)
    proj3(tmp_path / "far/old-other", "id: other\n", git=False)
    (tmp_path / "far/files").mkdir()
    (tmp_path / "far/files/a.txt").write_text("a", encoding="utf-8")
    if beside:
        proj4(ws / "x", "x", parents=[], children=[])
    name = "tcw-manifest.local.yaml" if personal else "tcw-manifest.yaml"
    (ws / on / ".tcw" / name).write_text(
        f"tcw-version: 4.0.0\nprojects:\n  x:\n    path: {entry}\n", encoding="utf-8")
    return proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n",
                 git=False), (ws / "m").resolve()


@pytest.mark.parametrize("on", ["m", "g"])
@pytest.mark.parametrize("beside", [False, True], ids=["nowhere else", "found by the search"])
@pytest.mark.parametrize("entry, why", [
    ("../../far/other", "which declares 'other', not 'x'"),
    ("../../far/old-other", "which declares 'other', not 'x'"),
    ("../../far/files", "which is not a TCW project: it holds files")])
def test_an_entry_for_another_folder_s_project_stops_the_run(
        tmp_path, on, beside, entry, why):
    a, m = entry_layout(tmp_path, on=on, entry=entry, beside=beside)
    with pytest.raises(ProjectGraphError):
        tcw4_answer(m, "x", m)
    found = family_of(a)
    assert found.member("x", "t", "f") is None
    (blocker,) = found.blockers
    assert blocker.code == "B5" and why in blocker.why, blocker
    assert Path(blocker.where) == m.parent / on / ".tcw/tcw-manifest.yaml", blocker


#: `~name` is always a folder beside the person's own there, whoever `name` is.
NOBODY = pytest.mark.skipif(sys.platform == "win32", reason=(
    "Windows gives every user name a home folder, so `~no-such-user` never fails to expand"))


@NOBODY
@pytest.mark.parametrize("on", ["m", "g"])
def test_an_entry_below_the_home_folder_of_nobody_stops_the_run(tmp_path, monkeypatch, on):
    """Only a personal manifest may hold such a path."""
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    a, m = entry_layout(tmp_path, on=on, entry="~no-such-user/x", beside=True, personal=True)
    with pytest.raises(ProjectGraphError, match="entry for 'x'"):
        tcw4_answer(m, "x", m)
    found = family_of(a)
    assert found.member("x", "t", "f") is None
    (blocker,) = found.blockers
    assert blocker.code == "B5" and "home" in blocker.why, blocker
    assert Path(blocker.where).name == "tcw-manifest.local.yaml", blocker


@pytest.mark.parametrize("entry", ["../../far/x", "../../far/none"], ids=["held", "absent"])
def test_another_project_s_entry_that_the_search_disagrees_with_stops_the_run(tmp_path, entry):
    a, m = entry_layout(tmp_path, on="g", entry=entry, beside=True)
    with pytest.raises(ProjectGraphError, match="is found at"):
        tcw4_answer(m, "x", m)
    found = family_of(a)
    assert found.member("x", "t", "f") is None
    (blocker,) = found.blockers
    assert blocker.code == "B20" and "by the search" in blocker.why, blocker
    assert "add an entry for 'x' to .tcw/tcw-manifest.yaml in" in blocker.fix, blocker


def test_the_member_s_own_entry_decides_against_the_search(tmp_path):
    a, m = entry_layout(tmp_path, on="m", entry="../../far/x", beside=True)
    far = (tmp_path / "far/x").resolve()
    assert tcw4_answer(m, "x", m) == far
    found = family_of(a)
    assert found.member("x", "t", "f").folder == far and found.blockers == []


@pytest.mark.parametrize("on", ["m", "g"])
def test_a_3x_copy_where_the_entry_says_is_accepted(tmp_path, on):
    a, _ = entry_layout(tmp_path, on=on, entry="../../far/old")
    found = family_of(a)
    assert found.member("x", "t", "f").folder == (tmp_path / "far/old").resolve()
    assert found.blockers == []


def test_another_project_s_entry_that_the_search_agrees_with_decides(tmp_path):
    a, m = entry_layout(tmp_path, on="g", entry="../x", beside=True)
    x = (tmp_path / "ws/x").resolve()
    assert tcw4_answer(m, "x", m) == x
    found = family_of(a)
    assert found.member("x", "t", "f").folder == x and found.blockers == []


def test_another_checkout_of_the_place_the_search_finds_agrees(tmp_path):
    """`g` places `x` in a linked worktree, and the search finds the main
    checkout's: the same place of one repository, which TCW 4 accepts."""
    a, m = entry_layout(tmp_path, on="g", entry="../../far/tree", beside=True)
    main = tmp_path / "ws/x"
    git(main, "init", "-q")
    git(main, "add", "-A")
    git(main, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
        "commit", "-qm", "x")
    git(main, "worktree", "add", "-q", "--detach", str(tmp_path / "far/tree"))
    tree = (tmp_path / "far/tree").resolve()
    assert tcw4_answer(m, "x", m) == tree
    found = family_of(a)
    assert found.member("x", "t", "f").folder == tree and found.blockers == []


def test_an_entry_that_cannot_be_expanded_makes_the_active_project_write_its_own(
        tcw, tmp_path, monkeypatch):
    """`a`'s parent `m` places `x` below the home folder of nobody, and does
    not name `x`, so nothing is asked from `m`. Without an entry of its own,
    `a` would fail at `m`'s; the search alone would have been enough."""
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    proj4(tmp_path / "m", "m", parents=[], children=[])
    proj4(tmp_path / "x", "x", parents=[], children=[])
    (tmp_path / "m/.tcw/tcw-manifest.local.yaml").write_text(
        "tcw-version: 4.0.0\nprojects:\n  x:\n    path: ~no-such-user/x\n", encoding="utf-8")
    a = proj3(tmp_path / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n"
                              "  upstream:\n    x: ../x\n", git=True)
    ran = tcw(["migrate"], a)
    assert ran.code == 0, ran
    assert tcw4_answer(a, "x", a) == (tmp_path / "x").resolve()


def test_a_member_s_entry_for_the_active_project_is_not_judged(tmp_path):
    """The project of the command is the folder the command runs in: TCW 4
    looks nowhere for it, so an entry that misplaces it stops nothing."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["x"], children=["a"])
    proj4(ws / "x", "x", parents=[], children=[])
    proj4(tmp_path / "far/other", "other", parents=[], children=[])
    write_manifest(ws / "m", {"a": "../../far/other"})
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    found = family_of(a)
    assert found.member("x", "t", "f").folder == (ws / "x").resolve()
    assert found.blockers == []


# Review round 1: what TCW 4 accepts, or never asks, must not stop the run.

def walked(a: Path):
    """`a`'s family after a walk over everything it reaches."""
    found = family_of(a)
    found._walk_to("\0")
    return found


def test_a_3x_copy_that_the_search_finds_is_no_disagreement(tmp_path):
    """TCW 4's search counts only copies it can read."""
    a, m = entry_layout(tmp_path, on="g", entry="../../far/x")
    proj3(tmp_path / "ws/x", "id: x\n", git=False)
    far = (tmp_path / "far/x").resolve()
    assert tcw4_answer(m, "x", m) == far
    found = walked(a)
    assert found.member("x", "t", "f").folder == far and found.blockers == []


@pytest.mark.parametrize("on, entry", [("m", "../../far/other"), ("g", "../../far/sib")],
                         ids=["wrong project", "search disagrees"])
def test_an_ancestor_s_child_that_the_run_does_not_need_stops_nothing(tmp_path, on, entry):
    """TCW 4 never follows an ancestor's children. When the run does need
    that project, and an entry is wrong, the reason is given."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["g"], children=["a", "sib"])
    proj4(ws / "g", "g", parents=[], children=[])
    for folder, project_id in (("ws/sib", "sib"), ("far/sib", "sib"), ("far/other", "other")):
        proj4(tmp_path / folder, project_id, parents=[], children=[])
    write_manifest(ws / on, {"sib": entry})
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    found = walked(a)
    found._walk_to("\0")                 # a second walk gives no reason either
    assert found.blockers == []
    sib = found.member("sib", "t", "f")
    if on == "m":
        assert sib is None and codes(found) == ["B5"]
    else:       # it stays where the search finds it, in every order (TCW-264)
        assert sib.folder == (ws / "sib").resolve() and found.blockers == []


def test_a_child_s_other_parent_stops_nothing_and_its_child_does(tmp_path):
    """The other way down: TCW 4 follows a child's children, not its other
    parents."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["a", "p"], children=["kid"])
    proj4(tmp_path / "far/other", "other", parents=[], children=[])
    a = proj3(ws / "a", "id: a\nprojects:\n  children:\n    m: ../m\n", git=False)
    write_manifest(ws / "m", {"p": "../../far/other"})
    assert [b.code for b in walked(a).blockers if "other" in b.why] == []
    write_manifest(ws / "m", {"kid": "../../far/other"})
    assert [b.code for b in walked(a).blockers if "other" in b.why] == ["B5"]


def test_an_entry_for_the_active_project_that_cannot_be_expanded_stops_nothing(
        tmp_path, monkeypatch):
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    ws = tmp_path / "ws"
    m = proj4(ws / "m", "m", parents=[], children=["a"])
    (m / ".tcw/tcw-manifest.local.yaml").write_text(
        "tcw-version: 4.0.0\nprojects:\n  a:\n    path: ~no-such-user/a\n", encoding="utf-8")
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    assert walked(a).blockers == []


def test_one_blocker_where_two_manifests_and_the_search_disagree(tmp_path):
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["g", "h", "x"], children=[])
    proj4(ws / "g", "g", parents=[], children=[])
    proj4(ws / "h", "h", parents=[], children=[])
    proj4(ws / "x", "x", parents=[], children=[])
    proj4(tmp_path / "far/x", "x", parents=[], children=[])
    write_manifest(ws / "g", {"x": "../x"})
    write_manifest(ws / "h", {"x": "../../far/x"})
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    found = walked(a)
    assert found.member("x", "t", "f") is None
    assert [b.code for b in found.blockers] == ["B20"]


def test_a_reason_set_aside_is_given_again_by_the_next_walk(tmp_path):
    """A conversion run again sets `blockers` back to an earlier list."""
    a, _ = entry_layout(tmp_path, on="m", entry="../../far/other")
    found = walked(a)
    (blocker,) = found.blockers
    found.blockers = []
    found._walk_to("\0")
    assert found.blockers == [blocker]


@pytest.mark.parametrize("text, why", [
    ("tcw-version: 4.0.0\nid: [\n", "cannot be read: invalid YAML"),
    ("tcw-version: 4.0.0\n", "cannot be read: missing or invalid project id"),
    ("tcw-version: 5.0.0\nid: x\n", "5.0.0")])
def test_a_configuration_tcw_4_cannot_read_stops_the_run(tmp_path, text, why):
    a, m = entry_layout(tmp_path, on="m", entry="../../far/bad")
    (tmp_path / "far/bad/.tcw").mkdir(parents=True)
    (tmp_path / "far/bad/.tcw/tcw-config.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(ProjectGraphError):
        tcw4_answer(m, "x", m)
    found = family_of(a)
    assert found.member("x", "t", "f") is None
    (blocker,) = found.blockers
    assert blocker.code == "B5" and why in blocker.why, blocker


def test_a_plain_file_where_the_entry_says_stops_the_run(tmp_path):
    a, m = entry_layout(tmp_path, on="m", entry="../../far/files/a.txt")
    with pytest.raises(ProjectGraphError):
        tcw4_answer(m, "x", m)
    found = family_of(a)
    assert found.member("x", "t", "f") is None
    (blocker,) = found.blockers
    assert "which cannot be listed" in blocker.why, blocker


def test_another_tool_s_file_beside_the_project_is_passed_over(tmp_path):
    """A root `tcw-config.yaml` that is not TCW's does not say which project
    is there (TCW-171)."""
    a, m = entry_layout(tmp_path, on="m", entry="../../far/x")
    far = (tmp_path / "far/x").resolve()
    (far / "tcw-config.yaml").write_text("theme: dark\n", encoding="utf-8")
    assert tcw4_answer(m, "x", m) == far
    found = family_of(a)
    found.member("x", "t", "f")
    assert found.blockers == []


def test_two_manifests_that_place_the_active_project_apart_stop_nothing(tmp_path):
    """TCW 4 looks nowhere for the project it runs in."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["g", "h"], children=["a"])
    for holder, copy in (("g", "far/a"), ("h", "far/b")):
        proj4(ws / holder, holder, parents=[], children=[])
        proj4(tmp_path / copy, "a", parents=[], children=[])
        write_manifest(ws / holder, {"a": f"../../{copy}"})
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    assert walked(a).blockers == []


def test_a_copy_whose_configuration_has_no_version_is_read_as_3x(tmp_path):
    a, _ = entry_layout(tmp_path, on="m", entry="../../far/plain")
    plain = tmp_path / "far/plain"
    (plain / ".tcw").mkdir(parents=True)
    (plain / ".tcw/tcw-config.yaml").write_text("id: x\n", encoding="utf-8")
    found = family_of(a)
    assert found.member("x", "t", "f").folder == plain.resolve()
    assert found.blockers == []


def test_a_folder_that_holds_only_git_is_not_on_this_machine(tmp_path):
    a, _ = entry_layout(tmp_path, on="m", entry="../../far/started")
    (tmp_path / "far/started/.git").mkdir(parents=True)
    found = family_of(a)
    assert found.member("x", "t", "f") is None
    (blocker,) = found.blockers
    assert "not on this machine" in blocker.why, blocker


def test_a_configuration_that_cannot_be_opened_says_so(tmp_path):
    a, m = entry_layout(tmp_path, on="m", entry="../../far/closed")
    (tmp_path / "far/closed/.tcw/tcw-config.yaml").mkdir(parents=True)
    with pytest.raises(ProjectGraphError, match="cannot be read"):
        tcw4_answer(m, "x", m)
    found = family_of(a)
    assert found.member("x", "t", "f") is None
    (blocker,) = found.blockers
    assert "cannot be read" in blocker.why, blocker


@pytest.mark.parametrize("case, code", [("damaged", "B5"), ("two folders", "B20")])
def test_a_conflict_that_does_not_depend_on_who_asks_always_stops_the_run(
        tmp_path, case, code):
    """`sib` is neither followed nor needed. But a damaged manifest fails
    every lookup that reads it, and which of two folders TCW 4 takes depends
    on its reading order (TCW-166, TCW-218)."""
    ws = tmp_path / "ws"
    m = proj4(ws / "m", "m", parents=["g", "h"], children=["a", "sib"])
    for holder in ("g", "h"):
        proj4(ws / holder, holder, parents=[], children=[])
        proj4(tmp_path / f"far/{holder}", "sib", parents=[], children=[])
        if case == "two folders":
            write_manifest(ws / holder, {"sib": f"../../far/{holder}"})
    if case == "damaged":
        (m / ".tcw/tcw-manifest.yaml").write_text(BROKEN["an unknown key"], encoding="utf-8")
        (m / ".tcw/tcw-config.yaml").write_text(
            "tcw-version: 4.0.0\nid: m\nchildren: [a, sib]\n", encoding="utf-8")
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    assert code in [b.code for b in walked(a).blockers]


# Review round 2: the same through the whole command, whose later steps look
# at every project the walk placed.

def family_with_a_wrong_entry(tmp_path: Path, case: str) -> Path:
    """`ws/a` (3.x) beside the 4.0 `ws/m`, whose manifest, or its parent
    `g`'s, places one project wrongly. Returns `a`."""
    ws = tmp_path / "ws"
    related = "children" if case == "a child's other parent" else "parent"
    proj4(ws / "m", "m", **({"parents": ["a", "p"], "children": []} if related == "children"
                            else {"parents": ["g"], "children": ["a", "sib"]}))
    proj4(ws / "g", "g", parents=[], children=[])
    for folder, project_id in (("ws/sib", "sib"), ("far/sib", "sib"), ("far/other", "other")):
        proj4(tmp_path / folder, project_id, parents=[], children=[])
    if related == "children":
        write_manifest(ws / "m", {"p": "../../far/other"})
    elif case == "wrong project":
        write_manifest(ws / "m", {"sib": "../../far/other"})
    else:
        write_manifest(ws / "g", {"sib": "../../far/sib"})
    return proj3(ws / "a", f"id: a\nprojects:\n  {related}:\n    m: ../m\n", git=True)


@pytest.mark.parametrize("case", ["wrong project", "search disagrees", "a child's other parent"])
def test_the_command_runs_where_tcw_4_has_nothing_against_the_result(tcw, tmp_path, case):
    a = family_with_a_wrong_entry(tmp_path, case)
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done
    forget_registries()
    checked = tcw(["validate"], a)
    assert checked.code == 0 and "0 errors, 0 warnings" in checked.out + checked.err, checked


@pytest.mark.parametrize("axis", ["taxonomy", "capabilities"])
def test_the_command_stops_when_an_extends_needs_the_misplaced_project(tcw, tmp_path, axis):
    a = family_with_a_wrong_entry(tmp_path, "wrong project")
    (a / f"docs/{axis}").mkdir(parents=True)
    (a / "tcw-config.yaml").write_text(
        f"id: a\nprojects:\n  parent:\n    m: ../m\n{axis}:\n  path: docs/{axis}\n"
        f"  extends:\n  - sib\n", encoding="utf-8")
    git(a, "add", "-A")
    git(a, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "x")
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 3 and "declares 'other', not 'sib'" in done.err, done


def test_one_blocker_for_a_conflict_two_steps_up(tmp_path):
    """`x` is asked from `g` while `m`'s parents are read, and again when
    the walk reaches `g`."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["g", "y"], children=[])
    proj4(ws / "g", "g", parents=["h", "k", "x"], children=[])
    for project_id in ("y", "h", "k", "x"):
        proj4(ws / project_id, project_id, parents=[], children=[])
    proj4(tmp_path / "far/x", "x", parents=[], children=[])
    write_manifest(ws / "h", {"x": "../x"})
    write_manifest(ws / "k", {"x": "../../far/x"})
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    found = family_of(a)
    found.member("y", "t", "f")             # a walk that stops on its way
    found._walk_to("\0")
    assert [b.code for b in found.blockers] == ["B20"]


def test_a_reason_set_aside_is_given_again_by_a_reading_that_can_go_without(tmp_path):
    """The placement is kept, so no walk runs to give it."""
    a, _ = entry_layout(tmp_path, on="m", entry="../../far/other")
    found = walked(a)
    (blocker,) = found.blockers
    found.blockers = []
    assert found.quiet("x") is None
    assert found.blockers == [blocker]


def test_parents_that_name_each_other_do_not_keep_the_run_from_ending(tmp_path):
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["g"], children=["a", "sib"])
    proj4(ws / "g", "g", parents=["m"], children=[])
    proj4(tmp_path / "far/other", "other", parents=[], children=[])
    write_manifest(ws / "m", {"sib": "../../far/other"})
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    assert "B5" not in [b.code for b in walked(a).blockers]


# Review round 3: one relative misplaces a project, another places it right.

def two_relatives(tmp_path: Path, order: tuple[str, str]) -> Path:
    """`ws/a` (3.x) has the parents `m` and `n`, in `order`, and the upstream
    `z`. `m` misplaces its child `y`, which nothing of `a` needs from `m`;
    `y` is also `n`'s parent, found at `ws/y`, so it is an ancestor of `a`,
    and its manifest places `z` elsewhere. Returns `a`."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=[], children=["a", "y"])
    proj4(ws / "n", "n", parents=["y"], children=["a"])
    proj4(ws / "y", "y", parents=[], children=["n"])
    for folder, project_id in (("ws/z", "z"), ("far/z", "z"), ("far/other", "other")):
        proj4(tmp_path / folder, project_id, parents=[], children=[])
    write_manifest(ws / "m", {"y": "../../far/other"})
    write_manifest(ws / "y", {"z": "../../far/z"})
    parents = "".join(f"    {p}: ../{p}\n" for p in order)
    return proj3(ws / "a", f"id: a\nprojects:\n  parent:\n{parents}"
                           f"  upstream:\n    z: ../z\n", git=True)


@pytest.mark.parametrize("order", [("m", "n"), ("n", "m")], ids=["m first", "n first"])
@pytest.mark.parametrize("walk_first", [False, True])
def test_the_right_placement_is_used_whatever_the_order(tmp_path, order, walk_first):
    a = two_relatives(tmp_path, order)
    y = (tmp_path / "ws/y").resolve()
    for ask in ("quiet", "member"):
        found = walked(a) if walk_first else family_of(a)
        held = found.quiet("y") if ask == "quiet" else found.member("y", "t", "f")
        assert held is not None and held.folder == y, ask
        assert found.placed["y"].declared_by == "n" and found.blockers == []


@pytest.mark.parametrize("order", [("m", "n"), ("n", "m")], ids=["m first", "n first"])
def test_an_ancestor_that_another_relative_misplaces_still_counts(tcw, tmp_path, order):
    """`y`'s manifest overrules the search for `z`, so `a` writes an entry of
    its own (M6). Taking `y` for absent left it out."""
    a = two_relatives(tmp_path, order)
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done
    written = yaml.safe_load((a / ".tcw/tcw-manifest.yaml").read_text(encoding="utf-8"))
    assert written["projects"] == {"z": {"path": "../z"}}
    forget_registries()
    path = tcw(["project", "path", "z"], a)
    assert (path.code, path.out.strip()) == (0, str((tmp_path / "ws/z").resolve())), path
    forget_registries()
    assert tcw(["validate"], a).code == 0


@pytest.mark.parametrize("right", ["g", "h"])
def test_a_project_in_two_folders_stops_the_run_whichever_is_right(tmp_path, right):
    """TCW-166's rule, as before: which of the two TCW 4 reads first is not
    known. One blocker, whatever the search finds."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["g", "h"], children=["a", "sib"])
    proj4(ws / "sib", "sib", parents=[], children=[])
    proj4(tmp_path / "far/sib", "sib", parents=[], children=[])
    for holder in ("g", "h"):
        proj4(ws / holder, holder, parents=[], children=[])
        write_manifest(ws / holder, {"sib": "../sib" if holder == right else "../../far/sib"})
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n", git=False)
    assert [b.code for b in walked(a).blockers] == ["B20"]


def test_a_walk_that_stopped_at_the_wrong_placement_goes_on(tmp_path):
    """The walk for `kin`, `m`'s last child, ends before `n` is read."""
    a = two_relatives(tmp_path, ("m", "n"))
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=[], children=["a", "y", "kin"])
    proj4(ws / "kin", "kin", parents=[], children=[])
    write_manifest(ws / "m", {"y": "../../far/other"})
    found = family_of(a)
    assert found.member("kin", "t", "f") is not None
    assert found.placed["y"].how == "conflict"
    held = found.quiet("y")
    assert held is not None and held.folder == (ws / "y").resolve()
    assert found.blockers == []


# Review round 4: TCW 4 walks up before it reads any child.

def entry_below(tmp_path: Path, entry: str, *, between: bool = False) -> Path:
    """`ws/a` (3.x) has the parent `m` and the child `kid`, whose manifest
    places `m`'s parent `x` at `entry`; the search finds `ws/x`. With
    `between`, `m` is the parent of `a`'s 3.x parent `b` instead, and `kid` is
    a child of `a`'s other parent `p` and of `m`. Returns `a`."""
    ws = tmp_path / "ws"
    above = "p" if between else "a"
    proj4(ws / "m", "m", parents=["x"], children=["b" if between else "a", "kid"])
    proj4(ws / "x", "x", parents=[], children=["m"])
    proj4(tmp_path / "far/x", "x", parents=[], children=["m"])
    proj4(tmp_path / "far/other", "other", parents=[], children=[])
    proj4(ws / "kid", "kid", parents=[above, "m"], children=[])
    write_manifest(ws / "kid", {"x": entry})
    if between:
        proj4(ws / "p", "p", parents=[], children=["a", "kid"])
        proj3(ws / "b", "id: b\nprojects:\n  parent:\n    m: ../m\n  children:\n    a: ../a\n",
              git=False)
        related = "  parent:\n    p: ../p\n    b: ../b\n"
    else:
        related = "  children:\n    kid: ../kid\n  parent:\n    m: ../m\n"
    return proj3(ws / "a", f"id: a\nprojects:\n{related}", git=True)


@pytest.mark.parametrize("entry", [
    "../../far/other", pytest.param("~no-such-user/x", marks=NOBODY)])
def test_a_child_s_wrong_entry_does_not_answer_for_an_ancestor(
        tcw, tmp_path, monkeypatch, entry):
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    a = entry_below(tmp_path, "../x")
    if entry.startswith("~"):
        (tmp_path / "ws/kid/.tcw/tcw-manifest.yaml").rename(
            tmp_path / "ws/kid/.tcw/tcw-manifest.local.yaml")
        (tmp_path / "ws/kid/.tcw/tcw-manifest.local.yaml").write_text(
            f"tcw-version: 4.0.0\nprojects:\n  x:\n    path: {entry}\n", encoding="utf-8")
    else:
        write_manifest(tmp_path / "ws/kid", {"x": entry})
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done
    forget_registries()
    checked = tcw(["validate"], a)
    assert checked.code == 0 and "0 errors, 0 warnings" in checked.out + checked.err, checked


def test_a_relative_s_child_does_not_answer_for_an_ancestor_behind_a_3x_parent(tcw, tmp_path):
    a = entry_below(tmp_path, "../../far/other", between=True)
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done


def test_a_child_that_places_an_ancestor_at_another_copy_still_stops_the_run(tcw, tmp_path):
    """TCW 4 checks the search's answer against that entry later."""
    a = entry_below(tmp_path, "../../far/x")
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 3 and "B20" in done.err, done


def test_a_child_s_wrong_entry_still_answers_for_a_project_below_it(tcw, tmp_path):
    """Walking down, TCW 4 has read `kid` when it asks `grandkid` for `x`."""
    ws = tmp_path / "ws"
    proj4(ws / "kid", "kid", parents=["a"], children=["grandkid"])
    proj4(ws / "grandkid", "grandkid", parents=["kid"], children=["x"])
    proj4(ws / "x", "x", parents=["grandkid"], children=[])
    proj4(tmp_path / "far/other", "other", parents=[], children=[])
    write_manifest(ws / "kid", {"x": "../../far/other"})
    a = proj3(ws / "a", "id: a\nprojects:\n  children:\n    kid: ../kid\n", git=True)
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 3 and "B5" in done.err and "'x'" in done.err, done
    # What TCW 4 itself says of the same family, with `a` migrated by hand.
    (a / "tcw-config.yaml").unlink()
    proj4(a, "a", parents=[], children=["kid"])
    forget_registries()
    checked = tcw(["validate"], a)
    assert checked.code != 0 and "other" in checked.out + checked.err, checked


def test_an_ancestor_that_an_extends_adds_is_above_before_the_links_are_converted(tcw, tmp_path):
    """Review round 5: `sib` becomes `a`'s parent by E2, and `kid`, read
    first, misplaces `sib`'s own parent `y`."""
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=[], children=["a", "sib"])
    proj4(ws / "sib", "sib", parents=["y"], children=["kid"])
    proj4(ws / "y", "y", parents=[], children=["sib"])
    proj4(ws / "kid", "kid", parents=["a", "sib"], children=[])
    proj4(tmp_path / "far/other", "other", parents=[], children=[])
    write_manifest(ws / "kid", {"y": "../../far/other"})
    a = proj3(ws / "a", "id: a\nprojects:\n  children:\n    kid: ../kid\n  parent:\n    m: ../m\n"
                        "taxonomy:\n  extends:\n  - sib\n", git=True)
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done
    forget_registries()
    checked = tcw(["validate"], a)
    assert checked.code == 0 and "0 errors, 0 warnings" in checked.out + checked.err, checked


# ── TCW-221: the order of the active project's children ─────────────────────

def two_places_for_z(tmp_path: Path, order: tuple[str, str], second: str = "z2") -> Path:
    """`ws` (3.x, ID `a`) has the children `s` (3.x) and `m` (4.0) in `order`,
    the upstream `x`, and extends `e`'s capabilities. `x`'s manifest places
    `z`, `m`'s other parent, at `z1`, and `e`'s at `second`. Returns `ws`."""
    proj4(tmp_path / "x", "x", parents=[], children=[])
    proj4(tmp_path / "e", "e", parents=[], children=[])
    for folder in ("z1", "z2"):
        proj4(tmp_path / folder, "z", parents=[], children=[])
    write_manifest(tmp_path / "x", {"z": "../z1"})
    write_manifest(tmp_path / "e", {"z": f"../{second}"})
    ws = tmp_path / "ws"
    proj4(ws / "m", "m", parents=["a", "z"], children=[])
    proj3(ws / "s", "id: s\nprojects:\n  parent:\n    a: ..\n  upstream:\n    e: ../../e\n",
          git=False)
    listed = "".join(f"    {child}: {child}\n" for child in order)
    return proj3(ws, f"id: a\nprojects:\n  children:\n{listed}  upstream:\n    x: ../x\n"
                     f"capabilities:\n  extends:\n  - e\n", git=True)


@pytest.mark.parametrize("order", [("s", "m"), ("m", "s")], ids=["s first", "m first"])
def test_the_order_of_the_children_does_not_decide(tcw, tmp_path, order):
    done = tcw(["migrate", "--no-jira"], two_places_for_z(tmp_path, order))
    assert done.code == 3 and "B20" in done.err and "'z'" in done.err, done


@pytest.mark.parametrize("order", [("s", "m"), ("m", "s")], ids=["s first", "m first"])
def test_two_manifests_that_agree_stop_nothing_in_either_order(tcw, tmp_path, order):
    done = tcw(["migrate", "--no-jira"], two_places_for_z(tmp_path, order, "z1"))
    assert done.code == 0, done


@pytest.mark.parametrize("order", [("s", "m"), ("m", "s")], ids=["s first", "m first"])
@pytest.mark.parametrize("holder", ["x", "e"])
def test_a_child_s_other_parent_that_one_manifest_places_stops_nothing(
        tcw, tmp_path, order, holder):
    """One manifest places `z` elsewhere than the search from `m` finds it.
    TCW 4, run in `a`, follows no descendant's other parents, and accepts it."""
    ws = two_places_for_z(tmp_path, order)
    proj4(ws / "z", "z", parents=[], children=[])
    (tmp_path / {"x": "e", "e": "x"}[holder] / ".tcw/tcw-manifest.yaml").unlink()
    done = tcw(["migrate", "--no-jira"], ws)
    assert done.code == 0, done


@pytest.mark.parametrize("order", [("s", "m"), ("m", "s")], ids=["s first", "m first"])
def test_one_walk_finds_the_two_places_in_either_order(tmp_path, order):
    """`e` is placed after `m`'s links were looked at when `m` is first."""
    found = walked(two_places_for_z(tmp_path, order))
    assert codes(found) == ["B20"]
    assert found.placed["z"].how == "conflict"


def test_two_places_for_a_child_s_parent_leave_the_project_s_own_entry_alone(tmp_path):
    ws = two_places_for_z(tmp_path, ("m", "s"))
    config = ws / "tcw-config.yaml"
    config.write_text(config.read_text(encoding="utf-8").replace(
        "    x: ../x\n", "    x: ../x\n    z: ../z1\n"), encoding="utf-8")
    found = walked(ws)
    assert codes(found) == ["B20"]
    assert found.placed["z"].folder == (tmp_path / "z1").resolve()
    assert found.placed["z"].here


@pytest.mark.parametrize("order", [("user", "member"), ("member", "user")], ids="-".join)
def test_a_child_that_finds_a_project_nowhere_does_not_hide_another_child_s_entry(
        tcw, tmp_path, order):
    """`base`, the parent, extends `core`, so the run must read `core`. Its
    place is known to `user` only; `member` (4.0) names it and finds nothing."""
    proj3(tmp_path / "libs/core", "id: core\n", git=False)
    proj3(tmp_path / "apps/base", "id: base\ntaxonomy:\n  extends:\n  - core\n", git=False)
    proj3(tmp_path / "apps/user", "id: user\nprojects:\n  parent:\n    ws: ../../ws\n"
                                  "    core: ../../libs/core\n", git=False)
    proj4(tmp_path / "apps/member", "member", parents=["ws", "core"], children=[])
    listed = "".join(f"    {child}: ../apps/{child}\n" for child in order)
    ws = proj3(tmp_path / "ws", "id: ws\nprojects:\n  parent:\n    base: ../apps/base\n"
                                f"  children:\n{listed}", git=True)
    done = tcw(["migrate", "--no-jira"], ws)
    assert done.code == 0, done


def test_the_project_s_own_entry_decides_also_when_its_folder_holds_nothing(tmp_path):
    """As in TCW 4. The entry's `repository` is what the project is fetched by."""
    proj3(tmp_path / "libs/core", "id: core\n", git=False)
    proj3(tmp_path / "ws/kid", "id: kid\nprojects:\n  parent:\n    ws: ..\n"
                               "    core: ../../libs/core\n", git=False)
    ws = proj3(tmp_path / "ws", "id: ws\nprojects:\n  children:\n    kid: kid\n"
                                "  upstream:\n    core:\n      path: ../nowhere/core\n"
                                "      repository:\n        url: https://example.invalid/core.git\n",
               git=True)
    found = walked(ws)
    assert found.quiet("core") is None
    assert found.placed["core"].declared_by == "ws"
    assert found.placed["core"].relation.repository.url == "https://example.invalid/core.git"


def test_a_project_found_nowhere_is_looked_for_again(tmp_path):
    """The walk to `near` ends at `m`, which finds `late` nowhere; `s`, not
    read yet, places it. `late`'s manifest is then the second that places
    `z`, so `m`'s links are compared again."""
    proj4(tmp_path / "x", "x", parents=[], children=[])
    proj4(tmp_path / "far/late", "late", parents=[], children=[])
    for folder in ("z1", "z2"):
        proj4(tmp_path / folder, "z", parents=[], children=[])
    write_manifest(tmp_path / "x", {"z": "../z1"})
    write_manifest(tmp_path / "far/late", {"z": "../../z2"})
    ws = tmp_path / "ws"
    proj4(ws / "near", "near", parents=[], children=[])
    proj4(ws / "m", "m", parents=["a", "z", "late", "near"], children=[])
    proj3(ws / "s", "id: s\nprojects:\n  parent:\n    a: ..\n  upstream:\n"
                    "    late: ../../far/late\n", git=False)
    proj3(ws, "id: a\nprojects:\n  children:\n    m: m\n    s: s\n  upstream:\n    x: ../x\n"
              "capabilities:\n  extends:\n  - late\n", git=True)
    found = family_of(ws)
    assert found.quiet("near") is not None
    assert (found.placed["late"].how, codes(found)) == ("absent", [])
    assert found.quiet("late") is not None
    assert codes(found) == ["B20"]


# ── TCW-263: a project that only the references name ────────────────────────

def term_of_a_grandparent(tmp_path: Path, where: str, parents: tuple[str, ...] = ("m", "n"),
                          misplaced: bool = False, told: bool = False,
                          refers: str = "term") -> Path:
    """`ws/a` (3.x) extends the taxonomy of its parent `n` and names `till`, a
    term of `n`'s parent `y`. `n` and `y` are beside each other in the folder
    `where`. `m`, `a`'s other parent, misplaces `y` when `misplaced`; `n`'s
    manifest places it when `told`. `refers`: what names the term."""
    ws, beside = tmp_path / "ws", tmp_path / where
    proj4(ws / "m", "m", parents=[], children=[])
    proj4(beside / "n", "n", parents=["y"], children=[])
    proj4(beside / "y", "y", parents=[], children=[])
    proj4(tmp_path / "far/other", "other", parents=[], children=[])
    make(beside / "y/docs/taxonomy/till", {
        "tcw-taxonomy.yaml": "tcw-version: 4.0.0\nname: Till\nkind: Vocabulary\n",
        "description.md": ""})
    if misplaced:
        write_manifest(ws / "m", {"y": "../../far/other"})
    if told:
        write_manifest(beside / "n", {"y": "../y"})
    link = "See [till](tcw://T/till).\n" if refers == "link" else "Shop.\n"
    make(ws / "a/docs/taxonomy/shop", {
        "meta.yaml": "name: Shop\nkind: Vocabulary\n"
                     + ("relatesTo: [till]\n" if refers == "term" else ""),
        "description.md": link})
    if refers == "capabilities.yaml":
        make(ws / "a/docs/work/2026-10-01-x", {
            "item.yaml": "title: X\nstage: inbox\n",
            "capabilities.yaml": "taxonomy:\n  changed:\n  - till\n"})
    at = {"m": "../m", "n": Path(os.path.relpath(beside / "n", ws / "a")).as_posix()}
    listed = "".join(f"    {p}: {at[p]}\n" for p in parents)
    return proj3(ws / "a", f"id: a\nprojects:\n  parent:\n{listed}"
                           f"taxonomy:\n  extends:\n  - n\n", git=True)


def migrated_entries(tcw, a: Path) -> dict:
    """`a` migrated, then found sound by `tcw validate`: its manifest."""
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0 and "A12" not in done.err, done
    forget_registries()
    checked = tcw(["validate"], a)
    assert checked.code == 0 and "0 errors, 0 warnings, 0 unresolved" in \
        checked.out + checked.err, checked
    path = a / ".tcw/tcw-manifest.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))["projects"] if path.is_file() else {}


@pytest.mark.parametrize("refers", ["term", "link", "capabilities.yaml"])
def test_a_project_only_a_reference_names_gets_an_entry_when_it_is_not_near(
        tcw, tmp_path, refers):
    a = term_of_a_grandparent(tmp_path, "far", ("n",), refers=refers)
    assert migrated_entries(tcw, a) == {"n": {"path": "../../far/n"},
                                        "y": {"path": "../../far/y"}}
    before = {p: p.read_bytes() for p in a.rglob("*") if p.is_file() and ".git" not in p.parts}
    assert tcw(["migrate", "--no-jira"], a).err.startswith("nothing to migrate")
    assert before == {p: p.read_bytes() for p in a.rglob("*")
                      if p.is_file() and ".git" not in p.parts}


@pytest.mark.parametrize("parents", [("m", "n"), ("n", "m")], ids="-".join)
@pytest.mark.parametrize("where", ["ws", "far"])
def test_a_project_a_reference_names_gets_an_entry_when_a_manifest_misplaces_it(
        tcw, tmp_path, where, parents):
    a = term_of_a_grandparent(tmp_path, where, parents, misplaced=True)
    assert migrated_entries(tcw, a)["y"] == {"path": Path(os.path.relpath(
        tmp_path / where / "y", a)).as_posix()}


def test_a_project_a_reference_names_gets_no_entry_where_tcw_4_finds_it(tcw, tmp_path):
    assert migrated_entries(tcw, term_of_a_grandparent(tmp_path / "near", "ws")) == {}
    told = term_of_a_grandparent(tmp_path / "told", "far", told=True)
    assert migrated_entries(tcw, told) == {"n": {"path": "../../far/n"}}


def test_a_project_no_reference_names_gets_no_entry(tcw, tmp_path):
    a = term_of_a_grandparent(tmp_path, "far", refers="nothing")
    assert migrated_entries(tcw, a) == {"n": {"path": "../../far/n"}}


@pytest.mark.parametrize("misplaced", [False, True])
def test_a_project_a_relative_places_by_its_repository(tcw, tmp_path, misplaced):
    """`n` is 3.x here. Its own run writes where `y` is fetched from."""
    a = term_of_a_grandparent(tmp_path, "far", misplaced=misplaced)
    (tmp_path / "far/n/.tcw/tcw-config.yaml").unlink()
    proj3(tmp_path / "far/n", "id: n\nprojects:\n  parent:\n    y:\n      path: ../y\n"
                              "      repository:\n        url: https://example.invalid/y.git\n"
                              "taxonomy:\n  extends:\n  - y\n", git=False)
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done
    entries = yaml.safe_load((a / ".tcw/tcw-manifest.yaml").read_text(encoding="utf-8"))
    assert ("y" in entries["projects"]) == misplaced


def test_a_project_decided_already_is_reported_once(tcw, tmp_path, monkeypatch):
    """`n`, named with an absolute path, has a term that `a` names."""
    monkeypatch.setenv("TCW_PROJECT_N", str(tmp_path / "far/n"))
    a = term_of_a_grandparent(tmp_path, "far", ("n",))
    make(tmp_path / "far/n/docs/taxonomy/till", {
        "tcw-taxonomy.yaml": "tcw-version: 4.0.0\nname: Till\nkind: Vocabulary\n",
        "description.md": ""})
    (tmp_path / "far/y/docs/taxonomy/till/tcw-taxonomy.yaml").unlink()
    (tmp_path / "far/y/docs/taxonomy/till/description.md").unlink()
    config = a / "tcw-config.yaml"
    config.write_text(config.read_text(encoding="utf-8").replace(
        "../../far/n", (tmp_path / "far/n").resolve().as_posix()), encoding="utf-8")
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done
    assert "n.taxonomy/till" in (a / "docs/taxonomy/shop/tcw-taxonomy.yaml").read_text(
        encoding="utf-8")
    for code in ("A11", "A14"):
        assert sum(line.startswith(f"  {code} ") for line in done.err.splitlines()) == 1, done.err


def test_a_project_that_is_not_here_gets_no_entry(tcw, tmp_path):
    """An item waits for one of `gone`, which `n` names and nobody places."""
    a = term_of_a_grandparent(tmp_path, "far", ("n",), refers="capabilities.yaml")
    proj4(tmp_path / "far/n", "n", parents=["gone", "y"], children=[])
    item = a / "docs/work/2026-10-01-x/item.yaml"
    item.write_text("title: X\nstage: inbox\nblocked-by:\n- gone/2026-10-02-z\n",
                    encoding="utf-8")
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done
    assert "gone.work/2026-10-02-z" in (item.parent / "tcw-work-item.yaml").read_text(
        encoding="utf-8")
    entries = yaml.safe_load((a / ".tcw/tcw-manifest.yaml").read_text(encoding="utf-8"))
    assert entries["projects"] == {"n": {"path": "../../far/n"}, "y": {"path": "../../far/y"}}


def test_an_entry_is_written_where_a_manifest_is_right_and_the_search_is_not(tcw, tmp_path):
    """`n`'s manifest places `y`, and another copy of `y` is beside `a`: TCW 4
    refuses to choose between the two."""
    a = term_of_a_grandparent(tmp_path, "far", told=True)
    proj4(tmp_path / "ws/y", "y", parents=[], children=[])
    assert migrated_entries(tcw, a)["y"] == {"path": "../../far/y"}


def n_is_3x(tmp_path: Path, of_y: str) -> Path:
    """`far/n` as a 3.x project whose entry for its parent `y` is `of_y`."""
    (tmp_path / "far/n/.tcw/tcw-config.yaml").unlink()
    return proj3(tmp_path / "far/n", f"id: n\nprojects:\n  parent:\n    y:\n{of_y}"
                                     f"taxonomy:\n  extends:\n  - y\n", git=False)


def entries_of(a: Path, name: str) -> dict:
    path = a / ".tcw" / name
    return yaml.safe_load(path.read_text(encoding="utf-8"))["projects"] if path.is_file() else {}


@pytest.mark.parametrize("url, beside", [
    ("y.git#v1", False), ("y.git\n        path: apps/server", False), ("y.git", True)],
    ids=["B3", "B3 of the parser", "B13"])
def test_an_entry_for_a_reference_never_stops_the_run(tcw, tmp_path, monkeypatch, url, beside):
    """`m` misplaces `y`. The entry that a relation would get stops the run:
    its address holds `#`, the folder in its repository is not how its path
    ends, or `../y` holds something else."""
    a = term_of_a_grandparent(tmp_path, "far", misplaced=True)
    n_is_3x(tmp_path, f"      repository:\n        url: https://example.invalid/{url}\n"
                      + ("" if beside else "      path: ../y\n"))
    if beside:
        monkeypatch.setenv("TCW_PROJECT_Y", str(tmp_path / "far/y"))
        make(tmp_path / "ws/y", {"readme.txt": "another thing\n"})
    done = tcw(["migrate", "--no-jira"], a)
    assert done.code == 0, done
    folder = os.path.realpath(tmp_path / "far/y")
    assert "y" not in entries_of(a, "tcw-manifest.yaml")
    assert entries_of(a, "tcw-manifest.local.yaml") == {"y": {"path": folder}}
    assert f"projects.y.path: {Path(folder).as_posix()}, where this run read 'y'" in done.err


def test_an_entry_is_relative_to_the_project_that_holds_it(tcw, tmp_path):
    """`n`, which is 3.x, places `y` relative to itself."""
    a = term_of_a_grandparent(tmp_path, "far", ("n",))
    n_is_3x(tmp_path, "      path: ../y\n")
    assert tcw(["migrate", "--no-jira"], a).code == 0
    assert entries_of(a, "tcw-manifest.yaml")["y"] == {"path": "../../far/y"}


def test_the_repository_of_a_sibling_is_no_manifest_of_this_project(tcw, tmp_path):
    """`a`'s item waits for one of `tee`, which `a`'s sibling `s` places by its
    repository. TCW 4 does not ask a sibling's manifest."""
    proj4(tmp_path / "far/m", "m", parents=[], children=["s", "a"])
    write_manifest(tmp_path / "far/m", {"a": "../../ws/a"})
    proj4(tmp_path / "far2/tee", "tee", parents=[], children=[])
    make(tmp_path / "far2/tee/docs/work/2026-10-02-z", {
        "tcw-work-item.yaml": "tcw-version: 4.0.0\ntitle: Z\nstage: inbox\n"})
    proj3(tmp_path / "far/s", "id: s\nprojects:\n  parent:\n    m: ../m\n  children:\n"
                              "    tee:\n      path: ../../far2/tee\n      repository:\n"
                              "        url: https://example.invalid/tee.git\n", git=False)
    make(tmp_path / "ws/a/docs/work/2026-10-01-x", {
        "item.yaml": "title: X\nstage: inbox\nblocked-by:\n- tee/2026-10-02-z\n"})
    a = proj3(tmp_path / "ws/a", "id: a\nprojects:\n  parent:\n    m: ../../far/m\n", git=True)
    assert tcw(["migrate", "--no-jira"], a).code == 0
    assert entries_of(a, "tcw-manifest.yaml")["tee"]["path"] == "../../far2/tee"
    forget_registries()
    checked = tcw(["validate"], a)
    assert checked.code == 0 and " 0 unresolved" in checked.out + checked.err, checked


@pytest.mark.parametrize("named", ["relative", "absolute", "extends"])
def test_an_entry_written_in_a_linked_worktree_is_read_from_there_and_once_merged(
        tcw, tmp_path, named):
    """The worktree lies deeper than the main checkout, inside it. TCW 4 reads
    a path that leaves it from the main checkout. `named`: how `a` names
    `n`, or that `a` extends `y` itself."""
    code = tmp_path / "code"
    proj4(code / "far/y", "y", parents=[], children=[])
    proj4(code / "other", "other", parents=[], children=[])
    make(code / "far/y/docs/taxonomy/till", {
        "tcw-taxonomy.yaml": "tcw-version: 4.0.0\nname: Till\nkind: Vocabulary\n",
        "description.md": ""}, git=False)
    proj4(code / "r/m", "m", parents=[], children=[])
    write_manifest(code / "r/m", {"y": "../../other"})
    proj4(code / "r/n", "n", parents=["y"], children=[])
    write_manifest(code / "r/n", {"y": "../../far/y"})
    make(code / "r/a/docs/taxonomy/shop", {
        "meta.yaml": "name: Shop\nkind: Vocabulary\nrelatesTo: [till]\n", "description.md": ""},
         git=False)
    at = (code / "r/n").as_posix() if named == "absolute" else "../n"
    proj3(code / "r/a", f"id: a\nprojects:\n  parent:\n    m: ../m\n    n: {at}\n"
                        f"taxonomy:\n  extends:\n  - {'y' if named == 'extends' else 'n'}\n",
          git=False)
    make(code / "r", {".gitignore": "/trees/\n"}, git=False)

    def git(folder: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True)

    git(code / "r", "init", "-q")
    git(code / "r", "add", "-A")
    git(code / "r", "commit", "-qm", "3.x")
    tree = code / "r/trees/deep/t"
    git(code / "r", "worktree", "add", "-q", "-b", "moved", str(tree))
    assert tcw(["migrate", "--no-jira"], tree / "a").code == 0
    assert entries_of(tree / "a", "tcw-manifest.yaml")["y"] == {"path": "../../far/y"}
    git(tree, "add", "-A")
    git(tree, "commit", "-qm", "migrated")
    git(code / "r", "merge", "-q", "moved")
    for folder in (tree / "a", code / "r/a"):
        forget_registries()
        checked = tcw(["validate"], folder)
        assert checked.code == 0 and "0 errors, 0 warnings, 0 unresolved" in \
            checked.out + checked.err, checked


def test_an_entry_path_is_read_alike_from_a_worktree_and_its_main_checkout(tmp_path):
    """`a` and `y` are repositories of their own, each with a worktree."""
    from tcw.migrate.config import _entry_path, _moved
    a = proj3(tmp_path / "ws/a", "id: a\n", git=True)
    y = proj4(tmp_path / "ws/y", "y", parents=[], children=[])
    far = proj4(tmp_path / "far/y", "y", parents=[], children=[])
    subprocess.run(["git", "init", "-q", str(y)], check=True)
    subprocess.run(["git", "init", "-q", str(far)], check=True)
    for folder, tree in ((a, "copies/deep/a"), (y, "copies/deep/y"), (a, "ws/a/trees/a")):
        for args in (["add", "-A"], ["commit", "-qm", "x", "--allow-empty"],
                     ["worktree", "add", "-q", "--detach", str(tmp_path / tree)]):
            subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True)
    beside, inside = ((tmp_path / t).resolve() for t in ("copies/deep/a", "ws/a/trees/a"))
    # Worktrees kept beside each other: the path reads the copy there, and `y`
    # itself from the main checkout.
    assert _entry_path(beside, beside.parent / "y", "y") == "../y"
    # The same where nothing is beside the main checkout: others have `y` there.
    only = proj4(tmp_path / "copies/deep/only", "only", parents=[], children=[])
    subprocess.run(["git", "init", "-q", str(only)], check=True)
    assert _entry_path(beside, only, "only") == "../only"
    # The path from the worktree would lead there, but not once merged.
    assert _entry_path(inside, far, "y") == "../../far/y"
    assert _moved(inside, far.parent / "n/../y", far, "y", None) == "../../far/y"
    assert _entry_path(a, far, "y") == "../../far/y"
