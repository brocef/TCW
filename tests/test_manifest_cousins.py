"""A project located through the manifest of a project another manifest
located (TCW-99 Design, "Locating a project", step 1: "then, going down, in
the manifests of the children already found").

The family the evaluation of TCW-118 met: a planning workspace `ws` lists
`app` and `srv`, each in its own folder beside it; `srv` lists its child
`plug`, a subfolder of `srv`'s folder. `app`'s manifest lists only `ws`. From
`app`, `plug` is in no manifest of `app` or its ancestors, and no folder next
to `app` or enclosing it is `plug`; only `srv`'s manifest, which `ws`'s
located, places it.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from tcw.errors import ProjectGraphError, UnknownProject
from tcw.project_files import LEGACY_PROJECT
from tcw.store.project import LEGACY_SENTINEL, FsProjectRegistry, forget_registries
from tests.families import Family, _project, build_family, item_folder
from tests.projectfiles import write_config, write_manifest
from tests.test_project_lookup import lookup, proj, reads  # noqa: F401  (a fixture)
from tests.work.projects import commit_all, git

MISSING = "no project with ID 'zz' is known or found near this one; check the spelling"


def workspace(tmp_path: Path) -> Family:
    family = Family(tmp_path)
    for project_id in ("ws", "app", "srv"):
        family.roots[project_id] = _project(tmp_path, project_id)
    family.roots["plug"] = _project(tmp_path / "srv", "plug")
    family.write_config("ws", {**family.config("ws"), "children": ["app", "srv"]})
    family.write_config("app", {**family.config("app"), "parents": ["ws"]})
    family.write_config("srv", {**family.config("srv"), "parents": ["ws"],
                                "children": ["plug"]})
    family.write_config("plug", {**family.config("plug"), "parents": ["srv"]})
    write_manifest(family["ws"], {"app": "../app", "srv": "../srv"})
    write_manifest(family["app"], {"ws": "../ws"})
    write_manifest(family["srv"], {"ws": "../ws", "plug": "plug"})
    for project_id in family.roots:
        family.item(project_id, item_folder(project_id))
    return family


def test_a_child_of_a_sibling_is_found_from_the_command_line(tmp_path):
    family = workspace(tmp_path)
    plug_item = f"plug.work/{item_folder('plug')}"
    path = family.run("app", "project", "path", "plug")
    assert (path.code, path.out.strip()) == (0, str(family["plug"].resolve()))
    shown = family.run("app", "work", "show", plug_item)
    assert shown.code == 0, shown.err
    assert item_folder("plug") in shown.out
    edited = family.run("app", "work", "edit", f"app.work/{item_folder('app')}",
                        "--blocked-by", plug_item)
    assert edited.code == 0, edited.err
    validated = family.run("app", "validate")
    assert validated.code == 0, validated.out + validated.err


def test_a_project_found_this_way_is_in_no_view(tmp_path):
    family = workspace(tmp_path)
    before = family.run("app", "project", "list")
    assert family.run("app", "project", "path", "plug").code == 0
    family.run("app", "work", "edit", f"app.work/{item_folder('app')}",
               "--blocked-by", f"plug.work/{item_folder('plug')}")
    after = family.run("app", "project", "list")
    assert before.code == after.code == 0
    assert before.out == after.out
    assert "plug" not in after.out
    listed = family.run("app", "work", "list")
    assert listed.code == 0, listed.err
    assert item_folder("plug") not in listed.out


def test_the_designs_example_reaches_a_sibling_through_the_parents_manifest(tmp_path):
    family = build_family(tmp_path, docs_passes="all")
    path = family.run("desktop", "project", "path", "server")
    assert (path.code, path.out.strip()) == (0, str(family["server"].resolve()))
    assert "server" not in family.run("desktop", "project", "list").out


def test_a_deeper_cousin_and_the_manifest_that_placed_it(tmp_path):
    """A child of a child of a sibling, listed only by its own parent's
    manifest, two manifests below the one `app`'s ancestor holds."""
    ws = proj(tmp_path / "ws", "ws", children=["app", "srv"])
    app = proj(tmp_path / "app", "app", parent=["ws"])
    srv = proj(tmp_path / "srv", "srv", parent=["ws"], children=["plug"])
    plug = proj(tmp_path / "srv" / "plug", "plug", parent=["srv"], children=["ext"])
    ext = proj(tmp_path / "srv" / "plug" / "x" / "ext", "ext", parent=["plug"])
    write_manifest(ws, {"app": "../app", "srv": "../srv"})
    write_manifest(app, {"ws": "../ws"})
    write_manifest(srv, {"plug": "plug"})
    write_manifest(plug, {"ext": "x/ext"})
    registry = FsProjectRegistry.open(app)
    assert registry.project_folder("ext", app) == ext
    assert registry.project_folder("plug", app) == plug
    assert registry.found("ext") is None              # located, not in the graph
    assert registry.get("ext") is None
    assert registry.placement("ext", app).owner == plug
    assert registry.check() == []


def test_the_nearest_manifest_decides(tmp_path):
    """Breadth first: an entry one manifest down decides over one two
    manifests down, whichever is listed first."""
    ws = proj(tmp_path / "ws", "ws")
    app = proj(tmp_path / "app", "app", parent=["ws"])
    deep = proj(tmp_path / "deep", "deep")
    near = proj(tmp_path / "near", "near")
    one = proj(tmp_path / "x" / "lib", "lib")
    proj(tmp_path / "y" / "lib", "lib")
    deeper = proj(tmp_path / "deeper", "deeper")
    write_manifest(ws, {"deep": "../deep", "near": "../near"})
    write_manifest(app, {"ws": "../ws"})
    write_manifest(deep, {"deeper": "../deeper"})
    write_manifest(deeper, {"lib": "../y/lib"})
    write_manifest(near, {"lib": "../x/lib"})
    assert lookup(app, "lib") == one


def test_a_stale_entry_in_an_unrelated_manifest_never_overrules_the_search(tmp_path):
    """The combined review of TCW-118: `srv`, a sibling of `app`, has an
    entry for `lib` naming a folder that is not on this machine, and the
    search from `app` finds `lib` beside it. The manifests reached only in
    passing are read after the search, so the search's answer stands and
    every command of `app` works, as it does with no such entry."""
    family = workspace(tmp_path)
    family.roots["lib"] = _project(tmp_path, "lib")
    family.write_config("lib", {**family.config("lib"), "children": ["app"]})
    family.write_config("app", {**family.config("app"), "parents": ["ws", "lib"]})
    write_manifest(family["srv"], {"ws": "../ws", "plug": "plug",
                                   "lib": "../elsewhere/lib"})
    family.item("lib", item_folder("lib"))
    path = family.run("app", "project", "path", "lib")
    assert (path.code, path.out.strip()) == (0, str(family["lib"].resolve())), path.err
    for args in (("work", "list"), ("validate",)):
        result = family.run("app", *args)
        assert result.code == 0, (args, result.out + result.err)


def test_the_search_decides_over_an_entry_reached_in_passing(tmp_path):
    """Two folders declare `lib`: one beside `app`, which the search finds,
    and one that only a sibling's manifest places. The search's answer is
    used, with no problem recorded."""
    ws = proj(tmp_path / "ws", "ws")
    app = proj(tmp_path / "app", "app", parent=["ws"])
    srv = proj(tmp_path / "srv", "srv", parent=["ws"])
    beside = proj(tmp_path / "lib", "lib")
    proj(tmp_path / "far" / "lib", "lib")
    write_manifest(ws, {"app": "../app", "srv": "../srv"})
    write_manifest(app, {"ws": "../ws"})
    write_manifest(srv, {"ws": "../ws", "lib": "../far/lib"})
    assert lookup(app, "lib") == beside


def test_a_wrong_entry_reached_in_passing_is_passed_over_for_a_right_one(tmp_path):
    """The search finds nothing. `srv`'s manifest places `lib` at a folder
    that declares another project, and `tools`'s, read after it, places it
    where it is: the wrong entry is passed over, unrecorded, and the right
    one decides."""
    ws = proj(tmp_path / "ws", "ws")
    app = proj(tmp_path / "app", "app", parent=["ws"])
    srv = proj(tmp_path / "srv", "srv", parent=["ws"])
    tools = proj(tmp_path / "tools", "tools", parent=["ws"])
    real = proj(tmp_path / "real" / "lib", "lib")
    write_manifest(ws, {"app": "../app", "srv": "../srv", "tools": "../tools"})
    write_manifest(app, {"ws": "../ws"})
    write_manifest(srv, {"lib": "../tools"})
    write_manifest(tools, {"lib": "../real/lib"})
    registry = FsProjectRegistry.open(app)
    assert registry.project_folder("lib", app) == real
    assert registry.check() == []


def test_an_entry_reached_in_passing_for_a_folder_not_here_gives_way(tmp_path):
    """A first entry naming a folder not on this machine gives way to a
    later one that finds the project."""
    ws = proj(tmp_path / "ws", "ws")
    app = proj(tmp_path / "app", "app", parent=["ws"])
    srv = proj(tmp_path / "srv", "srv", parent=["ws"])
    tools = proj(tmp_path / "tools", "tools", parent=["ws"])
    real = proj(tmp_path / "real" / "lib", "lib")
    write_manifest(ws, {"app": "../app", "srv": "../srv", "tools": "../tools"})
    write_manifest(app, {"ws": "../ws"})
    write_manifest(srv, {"lib": "../gone/lib"})
    write_manifest(tools, {"lib": "../real/lib"})
    assert lookup(app, "lib") == real


def test_a_3x_copy_the_search_finds_is_not_overruled_in_passing(tmp_path):
    """The search finds a 3.x `lib` beside `app`; a sibling's manifest
    places a 4.0 `lib` elsewhere. The search's answer stands: the lookup
    says to migrate the copy beside `app`, as it does with no such entry."""
    ws = proj(tmp_path / "ws", "ws")
    app = proj(tmp_path / "app", "app", parent=["ws"])
    srv = proj(tmp_path / "srv", "srv", parent=["ws"])
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / LEGACY_SENTINEL).write_text("id: lib\n")
    proj(tmp_path / "far" / "lib", "lib")
    write_manifest(ws, {"app": "../app", "srv": "../srv"})
    write_manifest(app, {"ws": "../ws"})
    write_manifest(srv, {"ws": "../ws", "lib": "../far/lib"})
    with pytest.raises(ProjectGraphError, match="tcw migrate"):
        FsProjectRegistry.open(app).project_folder("lib", app)


def test_a_cycle_of_manifests_ends_and_an_id_nowhere_is_unknown(tmp_path):
    ws = proj(tmp_path / "ws", "ws")
    app = proj(tmp_path / "app", "app", parent=["ws"])
    a = proj(tmp_path / "c" / "a", "a")
    b = proj(tmp_path / "c" / "b", "b")
    write_manifest(ws, {"a": "../c/a"})
    write_manifest(app, {"ws": "../ws"})
    write_manifest(a, {"b": "../b", "ws": "../../ws", "app": "../../app"})
    write_manifest(b, {"a": "../a", "ws": "../../ws"})
    registry = FsProjectRegistry.open(app)
    with pytest.raises(UnknownProject):
        registry.project_folder("zz", app)
    assert registry.project_folder("b", app) == b


def test_an_id_nowhere_keeps_todays_message(tmp_path):
    family = workspace(tmp_path)
    shown = family.run("app", "work", "show", f"zz.work/{item_folder('zz')}")
    assert shown.code == 1
    assert MISSING in shown.err
    assert family.run("app", "project", "path", "zz").code == 1


def test_forty_projects_read_each_manifest_once(tmp_path, reads):
    """Each project's manifests are read once for the whole command, however
    many lookups pass through them: a family of forty costs reads in
    proportion to forty, not to forty squared."""
    size = 40
    ws = proj(tmp_path / "ws", "ws")
    app = proj(tmp_path / "app", "app", parent=["ws"])
    write_manifest(app, {"ws": "../ws"})
    names = [f"p{n:02d}" for n in range(size)]
    for name in names:
        proj(tmp_path / "m" / name, name)
    write_manifest(ws, {name: f"../m/{name}" for name in names[:10]})
    for index, name in enumerate(names):
        listed = names[10 + index * 3: 13 + index * 3]
        if listed:
            write_manifest(tmp_path / "m" / name, {n: f"../{n}" for n in listed})
    registry = FsProjectRegistry.open(app)
    reads["read"].clear()
    for missing in ("zz", "zy", "zx"):
        with pytest.raises(UnknownProject):
            registry.project_folder(missing, app)
    for name in names:
        assert registry.project_folder(name, app) == (tmp_path / "m" / name).resolve()
    manifests = [p for p in reads["read"] if p.name.startswith("tcw-manifest")]
    assert len(manifests) == len(set(manifests))
    assert len(reads["read"]) <= 8 * (size + 2)


# -- TCW-169: a copy of the project reached in passing says what to do ------------------


def passing_layout(tmp_path: Path, *, cli: bool = False) -> dict[str, Path]:
    """The layout of TCW-169's Reproduction: `app` and `sib`, unrelated 4.0
    projects side by side, `app`'s manifest placing `sib`, and `sib`'s
    placing `lib` at `../x/lib`, a folder the search from `app` does not
    reach. The caller puts what it wants at `x/lib`. With `cli`, both are
    whole projects (stores, a git repository) that `tcw` can run in."""
    if cli:
        app, sib = _project(tmp_path, "app"), _project(tmp_path, "sib")
    else:
        app, sib = proj(tmp_path / "app", "app"), proj(tmp_path / "sib", "sib")
    write_manifest(app, {"sib": "../sib"})
    manifest = write_manifest(sib, {"lib": "../x/lib"})
    lib = tmp_path / "x" / "lib"
    lib.mkdir(parents=True)
    return {"app": app.resolve(), "sib": sib.resolve(), "lib": lib.resolve(),
            "manifest": manifest.resolve()}


def legacy_copy(folder: Path, project_id: str = "lib") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / LEGACY_SENTINEL).write_text(f"id: {project_id}\n")
    return folder.resolve()


def legacy_message(manifest: Path, folder: Path) -> str:
    return (f"{manifest.as_posix()}: entry for 'lib' in {manifest.as_posix()} places it at "
            f"{folder.as_posix()}, "
            f"which is {LEGACY_PROJECT}")


def test_a_3x_copy_reached_in_passing_says_to_migrate(tmp_path):
    at = passing_layout(tmp_path)
    legacy_copy(at["lib"])
    registry = FsProjectRegistry.open(at["app"])
    with pytest.raises(ProjectGraphError) as raised:
        registry.project_folder("lib", at["app"])
    assert str(raised.value) == legacy_message(at["manifest"], at["lib"])
    assert "tcw migrate" in str(raised.value)


def test_a_newer_copy_reached_in_passing_says_to_upgrade(tmp_path):
    at = passing_layout(tmp_path)
    write_config(at["lib"], "tcw-version: 99.0.0\nid: lib\n")
    with pytest.raises(ProjectGraphError) as raised:
        FsProjectRegistry.open(at["app"]).project_folder("lib", at["app"])
    assert f"places it at {Path(at['lib']).as_posix()}" in str(raised.value)
    assert "upgrade TCW" in str(raised.value)
    assert "check the spelling" not in str(raised.value)


def test_a_3x_copy_of_another_project_reached_in_passing_is_passed_over(tmp_path):
    at = passing_layout(tmp_path)
    legacy_copy(at["lib"], "zzz")
    registry = FsProjectRegistry.open(at["app"])
    with pytest.raises(UnknownProject, match="check the spelling"):
        registry.project_folder("lib", at["app"])
    assert registry.check() == []


def test_another_tools_root_file_reached_in_passing_is_passed_over(tmp_path):
    """A root `tcw-config.yaml` with no `id` is not a 3.x copy (TCW-171), so
    it is never told to migrate."""
    at = passing_layout(tmp_path)
    (at["lib"] / LEGACY_SENTINEL).write_text("theme: dark\n")
    with pytest.raises(UnknownProject, match="check the spelling"):
        FsProjectRegistry.open(at["app"]).project_folder("lib", at["app"])


def test_a_copy_reached_in_passing_comes_before_a_folder_not_here(tmp_path):
    at = passing_layout(tmp_path)
    sib0 = proj(tmp_path / "sib0", "sib0")
    write_manifest(at["app"], {"sib0": "../sib0", "sib": "../sib"})
    write_manifest(sib0, {"lib": "../nowhere/lib"})
    legacy_copy(at["lib"])
    with pytest.raises(ProjectGraphError) as raised:
        FsProjectRegistry.open(at["app"]).project_folder("lib", at["app"])
    assert str(raised.value) == legacy_message(at["manifest"], at["lib"])


def test_a_folder_found_in_passing_comes_before_a_copy(tmp_path):
    at = passing_layout(tmp_path)
    sib0 = proj(tmp_path / "sib0", "sib0")
    write_manifest(at["app"], {"sib0": "../sib0", "sib": "../sib"})
    write_manifest(sib0, {"lib": "../y/lib"})
    legacy_copy(tmp_path / "y" / "lib")
    proj(at["lib"], "lib")
    registry = FsProjectRegistry.open(at["app"])
    assert registry.project_folder("lib", at["app"]) == at["lib"]
    assert registry.check() == []


def test_the_search_decides_over_a_copy_reached_in_passing(tmp_path):
    at = passing_layout(tmp_path)
    legacy_copy(at["lib"])
    beside = proj(tmp_path / "lib", "lib")
    registry = FsProjectRegistry.open(at["app"])
    assert registry.project_folder("lib", at["app"]) == beside
    assert registry.check() == []


def test_a_copy_reached_in_passing_is_not_recorded_for_a_plain_lookup(tmp_path):
    at = passing_layout(tmp_path)
    legacy_copy(at["lib"])
    registry = FsProjectRegistry.open(at["app"])
    with pytest.raises(ProjectGraphError):
        registry.project_folder("lib", at["app"])
    assert registry.check() == []
    # Asked again, the same answer, still unrecorded.
    with pytest.raises(ProjectGraphError):
        registry.project_folder("lib", at["app"])
    assert registry.check() == []


def test_a_parent_link_reports_a_copy_reached_in_passing(tmp_path):
    at = passing_layout(tmp_path)
    proj(at["app"], "app", parent=["lib"])
    legacy_copy(at["lib"])
    registry = FsProjectRegistry.open(at["app"])
    messages = [f"{f.where}: {f.message}" for f in registry.check()]
    assert messages.count(legacy_message(at["manifest"], at["lib"])) == 1


def test_project_path_reports_a_copy_reached_in_passing(tmp_path):
    at = passing_layout(tmp_path, cli=True)
    legacy_copy(at["lib"])
    family = Family(tmp_path, {"app": at["app"]})
    result = family.run("app", "project", "path", "lib")
    assert result.code == 1
    assert legacy_message(at["manifest"], at["lib"]) in result.err
    assert "check the spelling" not in result.err


def test_validate_runs_to_the_end_with_an_unused_copy_reached_in_passing(tmp_path):
    at = passing_layout(tmp_path, cli=True)
    family = Family(tmp_path, {"app": at["app"]})
    without = family.run("app", "validate")
    legacy_copy(at["lib"])
    with_copy = family.run("app", "validate")
    assert without.code == with_copy.code == 0, with_copy.out + with_copy.err
    assert (with_copy.out, with_copy.err) == (without.out, without.err)
    assert str(at["lib"]) not in with_copy.out + with_copy.err


def test_validate_reports_a_parent_that_is_a_copy_reached_in_passing(tmp_path):
    at = passing_layout(tmp_path, cli=True)
    family = Family(tmp_path, {"app": at["app"]})
    family.write_config("app", {**family.config("app"), "parents": ["lib"]})
    legacy_copy(at["lib"])
    result = family.run("app", "validate")
    assert result.code == 1
    assert f"places it at {Path(at['lib']).as_posix()}, which is {LEGACY_PROJECT}" in result.out + result.err


def test_validate_reports_an_item_reference_to_a_copy_reached_in_passing(tmp_path):
    """A reference to another project's item looks that project up late, after
    validate has read the registry's problems. The copy's message is that
    reference's finding, nothing is recorded, and validate runs to its count."""
    at = passing_layout(tmp_path, cli=True)
    family = Family(tmp_path, {"app": at["app"]})
    family.item("app", item_folder("app"), **{"blocked-by": [f"lib.work/{item_folder('lib')}"]})
    legacy_copy(at["lib"])
    result = family.run("app", "validate")
    assert result.code == 1, result.out + result.err
    finding = (f"blocked-by lib.work/{item_folder('lib')} cannot be looked up: "
               f"{legacy_message(at['manifest'], at['lib'])}")
    assert finding in result.out
    assert "run 'tcw migrate' in it" in result.out
    assert "check the spelling" not in result.out + result.err
    assert result.err_lines[-1] == "1 error, 0 warnings, 0 unresolved"


def test_a_newer_parent_reached_in_passing_is_unresolved_and_says_to_upgrade(tmp_path):
    """A newer TCW's copy as a parent is read through the folder itself, so
    nothing is recorded and validate reports what it could not check."""
    at = passing_layout(tmp_path, cli=True)
    family = Family(tmp_path, {"app": at["app"]})
    family.write_config("app", {**family.config("app"), "parents": ["lib"]})
    write_config(at["lib"], "tcw-version: 99.0.0\nid: lib\n")
    assert FsProjectRegistry.open(at["app"]).check() == []
    result = family.run("app", "validate")
    assert result.code == 0, result.out + result.err
    unresolved = [line for line in result.lines if line.startswith("unresolved:")]
    assert len(unresolved) == 1, result.out
    assert f"{Path(at['lib']).as_posix()}/.tcw/tcw-config.yaml: was written by TCW 99.0" in unresolved[0]
    assert "upgrade TCW" in unresolved[0]
    assert "not on this machine" not in result.out + result.err


def test_a_child_link_reports_a_copy_reached_in_passing(tmp_path):
    at = passing_layout(tmp_path, cli=True)
    family = Family(tmp_path, {"app": at["app"]})
    family.write_config("app", {**family.config("app"), "children": ["lib"]})
    legacy_copy(at["lib"])
    message = legacy_message(at["manifest"], at["lib"])
    registry = FsProjectRegistry.open(at["app"])
    assert [f"{f.where}: {f.message}" for f in registry.check()] == [message]
    result = family.run("app", "validate")
    assert result.code == 1
    assert message in result.out


# -- What the error says of an entry passed over (TCW-170) --------------------

def _passing(tmp_path: Path, **entries) -> Path:
    """`app`, whose parent `lib` is listed only in the manifests of `srv` and
    `tools`, which `ws` places: `entries` says where each places it."""
    ws = proj(tmp_path / "ws", "ws")
    app = proj(tmp_path / "app" / "app", "app", parent=["ws", "lib"])
    write_manifest(ws, {"app": "../app/app", "srv": "../srv", "tools": "../tools"})
    write_manifest(app, {"ws": "../../ws"})
    for name in ("srv", "tools"):
        root = proj(tmp_path / name, name, parent=["ws"])
        write_manifest(root, {"lib": entries[name]} if name in entries else
                       "tcw-version: 4.0.0\nprojects: {}\n")
    full = tmp_path / "full"
    full.mkdir()
    (full / "notes.md").write_text("x\n")
    return app


def _said(app: Path, *argv: str):
    from tests.test_project_files_cli import tcw
    return tcw(app, *argv)


def test_an_entry_passed_over_is_named_with_its_reason(tmp_path):
    app = _passing(tmp_path, srv="../full")
    srv, full = tmp_path / "srv" / ".tcw" / "tcw-manifest.yaml", tmp_path / "full"
    why = (f"one entry was passed over: the entry for 'lib' in {srv.as_posix()} places it at {full.as_posix()}, which is "
           f"not a TCW project: it holds files and no .tcw/tcw-config.yaml; "
           f"no folder next to {app.as_posix()} or enclosing it declares it; correct that "
           f"entry, or add one to .tcw/tcw-manifest.yaml or .tcw/tcw-manifest.local.yaml")
    path = _said(app, "project", "path", "lib")
    assert (path.code, why in path.err) == (5, True), path
    checked = _said(app, "validate")
    assert (checked.code, why in checked.out) == (0, True), checked
    assert "no manifest lists it" not in path.err + checked.out + checked.err


def test_every_entry_passed_over_is_named(tmp_path):
    said = _said(_passing(tmp_path, srv="../full", tools="../ws"), "project", "path", "lib")
    assert said.code == 5, said
    assert "2 entries were passed over: the entry for 'lib' in " in said.err, said
    assert "; the entry for 'lib' in " in said.err, said
    assert "which declares 'ws', not 'lib'; no folder next to" in said.err, said
    assert "correct one of those entries, or add one to" in said.err, said


def test_an_entry_that_finds_the_project_leaves_nothing_to_say(tmp_path):
    app = _passing(tmp_path, srv="../full", tools="../real/lib")
    real = proj(tmp_path / "real" / "lib", "lib")
    said = _said(app, "project", "path", "lib")
    assert (said.code, said.out.strip(), "passed over" in said.err) == (0, str(real), False), said


def test_with_no_entry_anywhere_the_words_are_as_before(tmp_path):
    said = _said(_passing(tmp_path), "project", "path", "lib")
    assert said.code == 5 and "no manifest lists it, and no folder next to" in said.err, said
    assert "declares it; add it to .tcw/tcw-manifest.yaml or " in said.err, said


# ── TCW-167: two manifests as near that place one project at two folders ─────

def two_places(tmp_path: Path, *, order: list[str], second: str,
               own: dict | None = None) -> dict[str, Path]:
    """`app` names `lib` as a parent. The search from `app` does not find it.
    `ws`, the other parent, lists `one` and `two` in `order`; `one`'s manifest
    places `lib` at `x/lib` and `two`'s at `second`. `own` is added to `app`'s
    manifest."""
    roots = {"ws": proj(tmp_path / "ws", "ws"),
             "app": proj(tmp_path / "app", "app", parent=["ws", "lib"]),
             "one": proj(tmp_path / "one", "one"),
             "two": proj(tmp_path / "two", "two"),
             "x": proj(tmp_path / "x" / "lib", "lib"),
             "y": proj(tmp_path / "y" / "lib", "lib")}
    write_manifest(roots["ws"], {name: f"../{name}" for name in order})
    write_manifest(roots["app"], {"ws": "../ws", **(own or {})})
    write_manifest(roots["one"], {"lib": "../x/lib"})
    write_manifest(roots["two"], {"lib": second})
    return roots


@pytest.mark.parametrize("order, used, by, other, by_other", [
    (["one", "two"], "x", "one", "y", "two"), (["two", "one"], "y", "two", "x", "one")])
def test_two_manifests_as_near_that_disagree_are_a_warning(
        tmp_path, order, used, by, other, by_other):
    roots = two_places(tmp_path, order=order, second="../y/lib")
    registry = FsProjectRegistry.open(roots["app"])
    assert registry.project_folder("lib", roots["app"]) == roots[used]
    assert registry.check() == []
    (finding,) = registry.warning_findings()
    manifest = ".tcw/tcw-manifest.yaml"
    assert (finding.severity, finding.where) == ("warning", (roots[by] / manifest).as_posix())
    said = finding.message
    for text in (f"'lib' is placed at {roots[used].as_posix()} by", "which is used",
                 f"and at {roots[other].as_posix()} by", by_other, "to say which it is"):
        assert text in said, said
    assert registry.warnings() == [said]


def test_the_disagreement_is_said_once_and_fails_nothing(tmp_path):
    """`lib` is asked for by `app`, and by `app`'s other parent too."""
    roots = two_places(tmp_path, order=["one", "two"], second="../y/lib")
    proj(roots["ws"], "ws", parent=["lib"])
    proj(roots["app"], "app", parent=["lib", "ws"])     # an order both can keep
    family = Family(tmp_path)
    family.roots.update(roots)
    ran = family.run("app", "validate")
    assert ran.code == 0, ran.out + ran.err
    assert ran.out.count("which is used, and at") == 1, ran.out
    assert "projects: pass (1 warning)" in ran.err, ran.err


def test_a_project_s_own_entry_settles_it(tmp_path):
    roots = two_places(tmp_path, order=["one", "two"], second="../y/lib",
                       own={"lib": "../y/lib"})
    registry = FsProjectRegistry.open(roots["app"])
    assert registry.project_folder("lib", roots["app"]) == roots["y"]
    assert registry.warning_findings() == []


@pytest.mark.parametrize("second", ["../x/lib", "../gone/lib", "../one"],
                         ids=["the same folder", "not here", "another project"])
def test_no_disagreement(tmp_path, second):
    roots = two_places(tmp_path, order=["one", "two"], second=second)
    registry = FsProjectRegistry.open(roots["app"])
    assert registry.project_folder("lib", roots["app"]) == roots["x"]
    assert registry.warning_findings() == []


def test_a_nearer_manifest_decides_with_no_warning(tmp_path):
    """`two` is listed by `one`, one step further down, so the order of the
    lookup decides between them, not the order of writing."""
    roots = two_places(tmp_path, order=["one"], second="../y/lib")
    write_manifest(roots["one"], {"two": "../two", "lib": "../x/lib"})
    registry = FsProjectRegistry.open(roots["app"])
    assert registry.project_folder("lib", roots["app"]) == roots["x"]
    assert registry.warning_findings() == []


def test_the_same_place_in_two_checkouts_is_no_disagreement(tmp_path):
    roots = two_places(tmp_path, order=["one", "two"], second="../y/lib")
    shutil.rmtree(tmp_path / "y")
    git(tmp_path / "x", "init", "-q")
    commit_all(tmp_path / "x")
    git(tmp_path / "x", "worktree", "add", "-q", "--detach", str(tmp_path / "y"))
    registry = FsProjectRegistry.open(roots["app"])
    assert registry.project_folder("lib", roots["app"]) == roots["x"]
    assert registry.warning_findings() == []


@pytest.mark.parametrize("skipped", [False, True], ids=["personal files", "none"])
@pytest.mark.parametrize("chosen", ["x", "y"])
def test_the_advice_settles_it_for_every_project_that_asks(
        tmp_path, monkeypatch, chosen, skipped):
    """`app`'s two parents both name `lib`, and each lists `one` and `two`.
    An entry in one parent's manifest would leave the other with its own
    answer, and one ID in two folders is an error (TCW-167 review round 1)."""
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    if skipped:
        monkeypatch.setenv("TCW_NO_PERSONAL_CONFIG", "1")
    roots = {"x": proj(tmp_path / "x/lib", "lib"), "y": proj(tmp_path / "y/lib", "lib")}
    for name, place in (("one", "x"), ("two", "y")):
        write_manifest(proj(tmp_path / name, name), {"lib": f"../{place}/lib"})
    for name in ("p1", "p2"):
        write_manifest(proj(tmp_path / "far" / name, name, parent=["lib"]),
                       {"one": "../../one", "two": "../../two"})
    near = {"p1": "../../far/p1", "p2": "../../far/p2"}
    app = proj(tmp_path / "near/app", "app", parent=["p1", "p2"])
    write_manifest(app, near)
    registry = FsProjectRegistry.open(app)
    assert registry.check() == []
    (said,) = registry.warnings()
    file = ".tcw/tcw-manifest.yaml" if skipped else ".tcw/tcw-manifest.local.yaml"
    assert f"add an entry for 'lib' to {file} in {app.as_posix()}" in said, said
    if skipped:
        write_manifest(app, {**near, "lib": f"../../{chosen}/lib"})
    else:
        (app / file).write_text(f"tcw-version: 4.0.0\nprojects:\n  lib: ../../{chosen}/lib\n",
                                encoding="utf-8")
    forget_registries()
    settled = FsProjectRegistry.open(app)
    assert settled.check() == [] and settled.warnings() == []
    assert settled.project_folder("lib", app) == roots[chosen]
