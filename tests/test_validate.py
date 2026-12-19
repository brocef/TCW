"""`tcw validate` — aggregate YAML + tcw:// link + component-check pass."""

import os
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

from nodeconfig import set_component_key

from tcw.cli import main
from tcw.store.fs import FsCapabilitiesStore, FsTaxonomyStore, init
from tcw.validate import validate
from tests.projectfiles import config_file, write_config, write_config_file
from tests.projectfiles import write_manifest
from tests.statefiles import CAPABILITY_STATE, TAXONOMY_STATE, write_state


def node(
    tmp_path: Path,
    name: str = "repo",
    project_id: str | None = None,
    components: list[str] | None = None,
) -> Path:
    root = tmp_path / name
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "t"], check=True)
    init(components or ["taxonomy", "capabilities", "work"], root, project_id)
    return root


def connect(parent: Path, child: Path) -> None:
    parent_config_path = config_file(parent)
    child_config_path = config_file(child)
    parent_config = yaml.safe_load(parent_config_path.read_text())
    child_config = yaml.safe_load(child_config_path.read_text())
    parent_id = parent_config["id"]
    child_id = child_config["id"]
    parent_config.setdefault("children", []).append(child_id)
    child_config["parents"] = [parent_id]
    write_config_file(parent_config_path, yaml.safe_dump(parent_config, sort_keys=False))
    write_config_file(child_config_path, yaml.safe_dump(child_config, sort_keys=False))
    write_manifest(parent, {child_id: os.path.relpath(child, parent)})
    write_manifest(child, {parent_id: os.path.relpath(parent, child)})


def _vocabless_feature(root: Path, slug: str) -> None:
    """A Feature carrying no vocabulary ref. `add` refuses it now, so write the
    node directly — the point of these tests is that `check` still reports it."""
    d = root / "docs" / "taxonomy" / slug
    d.mkdir(parents=True)
    write_state(d / TAXONOMY_STATE, f"name: {slug.title()}\nkind: Feature\nrelatesTo: []\n")
    (d / "description.md").write_text("")


def _body(root: Path, path: str, text: str) -> None:
    """Write a capability description body (a scanned *.md file)."""
    FsCapabilitiesStore.open(root).add(path, name=path.rsplit("/", 1)[-1].title())
    (root / "docs" / "capabilities" / path / "description.md").write_text(text, encoding="utf-8")


# ── clean node ────────────────────────────────────────────────────────────────

def test_clean_node_ok(tmp_path):
    root = node(tmp_path)
    FsTaxonomyStore.open(root).add("Login", slug="auth")
    assert validate(root) == []


def test_valid_tcw_link_ok(tmp_path):
    root = node(tmp_path)
    FsTaxonomyStore.open(root).add("Login", slug="auth")
    _body(root, "signin", "See [the term](tcw://test-project.taxonomy/auth).")
    assert validate(root) == []


# ── (a) YAML ─────────────────────────────────────────────────────────────────

def test_bad_yaml_syntax_does_not_crash_and_skips_checks(tmp_path):
    root = node(tmp_path)
    write_state(root / "docs" / "capabilities" / "x" / CAPABILITY_STATE, "a: [unterminated\n")
    notes: list[str] = []
    findings = validate(root, notes=notes)
    assert any(CAPABILITY_STATE in f.where for f in findings)
    assert any("checks skipped" in n for n in notes), notes
    # No taxonomy/capabilities check ran: the YAML error is the only finding.
    assert len(findings) == 1, findings


# ── (b) tcw:// links ─────────────────────────────────────────────────────────

def test_dangling_link_is_a_problem(tmp_path):
    root = node(tmp_path)
    _body(root, "signin", "Broken [x](tcw://test-project.capabilities/does-not-exist).")
    problems = [str(f) for f in validate(root)]
    assert any("tcw://test-project.capabilities/does-not-exist → no capability "
               "test-project.capabilities/does-not-exist" in p for p in problems), problems


def test_upward_epic_link_validates(tmp_path):
    """GitHub issue #7: a child node's slice links its parent's epic in prose."""
    from tcw.store.fs import FsWorkStore
    root = node(tmp_path, "root", "root")
    child = node(tmp_path, "child", "child")
    connect(root, child)

    epic = FsWorkStore.open(root).create("Parent epic", created="2026-01-01")
    slice_ = FsWorkStore.open(child).create("Slice", created="2026-01-02")
    FsWorkStore.open(child).write_artifact(
        slice_.slug, "initial-request",
        f"Epic: [Parent epic](tcw://root.work/{epic.slug})\n")
    assert validate(child) == []


def test_link_to_unregistered_project_names_the_cause(tmp_path):
    root = node(tmp_path)
    _body(root, "signin", "Bad [x](tcw://ghost.work/2026-01-01-x).")
    problems = [str(f) for f in validate(root)]
    assert any("no project with ID 'ghost'" in p for p in problems), problems


def test_malformed_link_is_a_problem(tmp_path):
    root = node(tmp_path)
    _body(root, "signin", "Bad [x](tcw://no-axis-here).")
    problems = [str(f) for f in validate(root)]
    assert any("tcw://no-axis-here" in p for p in problems)


@pytest.mark.parametrize("scheme", ["TCW", "Tcw"])
def test_an_upper_case_scheme_link_is_read(tmp_path, scheme):
    """TCW-155 AC 1: a link whose scheme is not lower case is checked as the
    lower-case link is: nothing when it names something, the same error when
    it names nothing."""
    root = node(tmp_path, "upper")
    FsTaxonomyStore.open(root).add("Login", slug="auth")
    _body(root, "signin", f"See [x]({scheme}://test-project.taxonomy/auth).")
    assert validate(root) == []
    (root / "docs" / "capabilities" / "signin" / "description.md").write_text(
        f"See [x]({scheme}://test-project.taxonomy/nope).")
    [found] = validate(root)
    lower = node(tmp_path, "lower")
    _body(lower, "signin", "See [x](tcw://test-project.taxonomy/nope).")
    [expected] = validate(lower)
    assert expected.severity == "error"
    assert found.severity == expected.severity
    assert found.where == expected.where
    assert found.message.replace(f"{scheme}://", "tcw://") == expected.message


@pytest.mark.parametrize("text", [
    "Write `[x](TCW://test-project.taxonomy/nope)` in prose.",
    "Example:\n\n```\n[x](TCW://test-project.taxonomy/nope)\n```\n",
])
def test_an_upper_case_scheme_link_in_code_is_ignored(tmp_path, text):
    """TCW-155 AC 2."""
    root = node(tmp_path)
    _body(root, "signin", text)
    assert validate(root) == []


def test_link_in_fenced_code_block_is_ignored(tmp_path):
    root = node(tmp_path)
    _body(root, "signin", "Example:\n\n```\n[x](tcw://test-project.capabilities/nope)\n```\n")
    assert validate(root) == []


def test_link_in_inline_code_is_ignored(tmp_path):
    root = node(tmp_path)
    _body(root, "signin", "Write `[x](tcw://test-project.capabilities/nope)` in prose.")
    assert validate(root) == []


def test_adjacent_backtick_runs_do_not_leak(tmp_path):
    # A doc teaching the scheme with adjacent backtick runs (```` ``` ````) must
    # still ignore an inline `](tcw://…)` example — no false positive.
    root = node(tmp_path)
    _body(root, "signin", "strip fenced ```` ``` ```` then match `](tcw://…)` targets")
    assert validate(root) == []


# ── (c) component checks ─────────────────────────────────────────────────────

def test_component_check_failure_surfaces(tmp_path):
    root = node(tmp_path)
    # A Feature with no vocabulary ref -> taxonomy check() flags it.
    _vocabless_feature(root, "search")
    problems = validate(root)
    assert any(p.where == "docs/taxonomy/search" and "vocabulary" in p.message
               for p in problems), problems


# ── CLI exit codes ───────────────────────────────────────────────────────────

def test_cli_clean_exits_0(tmp_path, monkeypatch, capsys):
    root = node(tmp_path)
    monkeypatch.chdir(root)
    assert main(["validate"]) == 0
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.splitlines()[-1] == "0 errors, 0 warnings, 0 unresolved"


def test_cli_problem_exits_1(tmp_path, monkeypatch, capsys):
    root = node(tmp_path)
    _body(root, "signin", "Broken [x](tcw://test-project.capabilities/nope).")
    monkeypatch.chdir(root)
    assert main(["validate"]) == 1


def test_cli_checks_only_the_current_project(tmp_path, monkeypatch, capsys):
    """TCW-73 Design 6: no walk over descendants; a broken child is the
    child's own run to report."""
    root = node(tmp_path, "root", "root")
    child = node(tmp_path, "child", "child")
    grandchild = node(tmp_path, "grandchild", "grandchild")
    connect(root, child)
    connect(child, grandchild)
    _body(grandchild, "signin", "Broken [x](tcw://grandchild.capabilities/nope).")

    monkeypatch.chdir(root)
    assert main(["validate"]) == 0
    assert capsys.readouterr().out == ""
    monkeypatch.chdir(grandchild)
    assert main(["validate"]) == 1
    assert "tcw://grandchild.capabilities/nope" in capsys.readouterr().out


# ── the same verdict in every checkout ────────────────────────────────────────
#
# The defect this closes was not that references to resolved work dangled — it
# was that they dangled *somewhere else*. `completed/` and `discarded/` are
# gitignored by default, and completion moves the item's folder there rather
# than removing it, so it survives on the machine that ran the transition and
# never reaches any other clone. `tcw validate` therefore answered `validate OK`
# for whoever completed the item and reported a problem for everyone else, at
# the same commit. Wired as a `complete` pre-hook, as this project wires it, that
# made completion impossible in a fresh checkout.

def _resolved_item_referenced_by_a_tracked_file(root: Path) -> str:
    from tcw.store.fs import FsWorkStore
    st = FsWorkStore.open(root)
    slug = st.create_work("A finished thing").item.slug
    st.start(slug, owner="t")
    st.complete(slug, "done", [])
    (root / "docs" / "work" / "inbox" / "ref.md").write_text(
        f"see [the finished thing](tcw://test-project.work/{slug})\n")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "a reference"], check=True)
    return slug


def test_a_reference_to_resolved_work_validates_where_it_was_resolved(tmp_path):
    root = node(tmp_path)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "seed"], check=True)
    _resolved_item_referenced_by_a_tracked_file(root)
    assert validate(root) == []


def test_the_same_reference_validates_in_a_fresh_clone(tmp_path):
    """The half that used to fail. Nothing about the commit differs — only
    whether the ignored folder happens to be sitting in the working tree."""
    root = node(tmp_path)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "seed"], check=True)
    slug = _resolved_item_referenced_by_a_tracked_file(root)

    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(root), str(clone)], check=True)
    assert not (clone / "docs" / "work" / "completed" / slug).exists()   # really gone
    assert validate(clone) == []


def test_a_typo_reference_still_fails_in_both(tmp_path):
    """The graveyard must not turn every unresolvable reference into a pass."""
    root = node(tmp_path)
    (root / "docs" / "work" / "inbox" / "ref.md").write_text(
        "see [a typo](tcw://test-project.work/2026-01-01-never-created)\n")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "seed"], check=True)

    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(root), str(clone)], check=True)
    for where in (root, clone):
        problems = [str(f) for f in validate(where)]
        assert any("no work item test-project.work/2026-01-01-never-created" in p
                   for p in problems), (where, problems)


# ── unreachable connected projects ────────────────────────────────────────────


def test_an_absent_connected_project_is_reported_and_not_fatal(tmp_path, monkeypatch, capsys):
    root = node(tmp_path)
    config_path = config_file(root)
    config = yaml.safe_load(config_path.read_text())
    config["children"] = ["gone-project"]
    write_config_file(config_path, yaml.safe_dump(config, sort_keys=False))
    write_manifest(root, {"gone-project": os.path.relpath(tmp_path / "gone", root)})
    monkeypatch.chdir(root)
    assert main(["validate"]) == 0
    [line] = capsys.readouterr().out.splitlines()
    assert line.startswith("unresolved: ")
    # TCW-107 Design 6.2: a project not on this machine.
    assert "project 'gone-project' is not on this machine" in line


def test_a_real_graph_error_still_fails(tmp_path, monkeypatch, capsys):
    root = node(tmp_path)
    other = tmp_path / "other"
    other.mkdir()
    write_config(other, "id: other-project\nid: dupe\n")
    config_path = config_file(root)
    config = yaml.safe_load(config_path.read_text())
    config["children"] = ["other-project", "gone-project"]
    write_config_file(config_path, yaml.safe_dump(config, sort_keys=False))
    write_manifest(root, {"other-project": os.path.relpath(other, root),
                          "gone-project": os.path.relpath(tmp_path / "gone", root)})
    monkeypatch.chdir(root)
    assert main(["validate"]) == 1
    assert "duplicate key" in capsys.readouterr().out


# ── a node that keeps no board ───────────────────────────────────────────────

def _bare_node(tmp_path: Path, name: str, project_id: str) -> Path:
    """A registered node with no component scaffolded at all — which `init`
    cannot produce, because an empty component list means "the usual three"."""
    root = tmp_path / name
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    write_config(root, f"id: {project_id}\n")
    return root


def test_a_node_that_keeps_no_board_validates_clean(tmp_path):
    """A repository root registered purely so its packages can reach each other
    keeps no work store, and every other command already knows it — `tcw work
    nodes` prints `(no work store)`. `validate` checked the component anyway,
    because "has a tcw-config.yaml" is true of every node, and reported the
    default `docs/work` as a missing directory.
    """
    root = _bare_node(tmp_path, "routing", "routing-project")
    assert not (root / "docs" / "work").exists()
    assert validate(root) == []


def test_a_node_that_claims_a_board_it_cannot_open_still_says_so(tmp_path):
    """The other half. The fallback exists so a declared store that will not open
    reports why rather than being skipped, and narrowing what counts as a claim
    must not lose that."""
    root = _bare_node(tmp_path, "claims", "claims-project")
    config_path = config_file(root)
    config = yaml.safe_load(config_path.read_text())
    config["work"] = {"path": "nowhere"}
    write_config_file(config_path, yaml.safe_dump(config, sort_keys=False))
    problems = [str(f) for f in validate(root)]
    assert any("work.path is not a directory" in p for p in problems)


def test_a_node_declaring_only_tags_is_not_claiming_a_board(tmp_path):
    """A `work:` section that carries tags or documentation entries says nothing
    about where a store is, so it must not conjure one."""
    root = _bare_node(tmp_path, "tagged", "tagged-project")
    config_path = config_file(root)
    config = yaml.safe_load(config_path.read_text())
    config["work"] = {"tags": ["bug", "docs"]}
    write_config_file(config_path, yaml.safe_dump(config, sort_keys=False))
    assert validate(root) == []


# ── a broken configured path is its own problem ──────────────────────────────
#
# `tcw validate` exists to enumerate a node's configuration problems. A node
# with both a `<component>.path` that holds no store and a declaration that has
# not been provisioned has two, and used to be told one.


def _node_with(tmp_path: Path, *, work: dict) -> Path:
    """A node whose `work` section is written entirely by the caller.

    No key the resolution ladder branches on is defaulted here: a helper that
    supplied a path or a repository of its own would fix an axis these tests
    exist to vary, which is how three unreachable cells shipped in this area
    before.
    """
    import yaml as _yaml

    root = tmp_path / "code"
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "t"], check=True)
    init(["work"], root, "corelib")
    config_path = config_file(root)
    config = _yaml.safe_load(config_path.read_text()) or {}
    config.setdefault("work", {}).update(work)
    write_config_file(config_path, _yaml.safe_dump(config, sort_keys=False))
    return root


def _half_a_store(tmp_path: Path) -> Path:
    half = tmp_path / "half-a-store"
    (half / "backlog").mkdir(parents=True)
    return half


def test_a_broken_path_and_an_unprovisioned_declaration_are_two_problems(tmp_path):
    half = _half_a_store(tmp_path)
    root = _node_with(tmp_path, work={
        "path": os.path.relpath(half, tmp_path / "code"),
        "repository": {"url": "https://example.invalid/orchestrator.git"},
    })

    problems = [str(f) for f in validate(root)]

    assert len(problems) == 2, problems
    joined = "\n".join(problems)
    assert str(half) in joined, "the unusable configured path must be named"
    assert "has not been provisioned here" in joined


def test_an_absent_path_with_a_declaration_is_one_problem(tmp_path):
    """The ordinary case a declaration exists for: this machine has only the
    code repository. Nothing about the configured path may be said."""
    root = _node_with(tmp_path, work={
        "path": "../nowhere/stores/corelib",
        "repository": {"url": "https://example.invalid/orchestrator.git"},
    })

    problems = [str(f) for f in validate(root)]

    assert len(problems) == 1, problems
    assert "nowhere" not in problems[0]
    assert [f.severity for f in validate(root)] == ["unresolved"]
    assert "tcw project provision" in problems[0]


@pytest.mark.parametrize("component", ["taxonomy", "capabilities", "work"])
def test_a_path_that_is_a_file_is_an_error_beside_the_store_not_fetched(tmp_path, component):
    """The path is wrong here; the store is only not here yet (TCW-208)."""
    root = _node_with(tmp_path, work={})
    (tmp_path / "a-file").write_text("not a store")
    set_component_key(root, component, "path", "../a-file")
    set_component_key(root, component, "repository",
                      {"url": "https://example.invalid/orchestrator.git"})
    found = [f for f in validate(root) if f.message.startswith(component)
             or "has not been provisioned here" in f.message]
    assert [f.severity for f in found] == ["error", "unresolved"], found
    assert "a-file" in found[0].message
    assert "tcw project provision" in found[1].message


@pytest.mark.parametrize("component", ["taxonomy", "capabilities", "work"])
def test_a_path_that_is_a_file_is_an_error_with_no_declaration(tmp_path, component):
    root = _node_with(tmp_path, work={})
    (tmp_path / "a-file").write_text("not a store")
    set_component_key(root, component, "path", "../a-file")
    found = [f for f in validate(root) if "a-file" in f.message]
    assert found and {f.severity for f in found} == {"error"}, found
    if component == "work":
        assert len(found) == 1, found


def test_a_malformed_declaration_is_still_an_error(tmp_path):
    root = _node_with(tmp_path, work={"path": "../nowhere", "repository": {"url": 7}})
    assert "error" in [f.severity for f in validate(root)]


def test_a_broken_path_is_reported_even_when_the_declaration_answers(tmp_path):
    """Independence is the load-bearing part.

    Checking the configured path only when resolution fails would miss exactly
    the user this helps: the one whose provisioned store works, so nothing ever
    tells them the path they wrote is wrong and they are silently reading a
    second copy.
    """
    import subprocess

    remote = tmp_path / "orchestrator"
    store = remote / "docs/work/corelib"
    for name in ("inbox", "backlog", "active", "review", "completed", "discarded"):
        (store / name).mkdir(parents=True)
        (store / name / ".gitkeep").write_text("")
    subprocess.run(["git", "init", "-q", "-b", "main", str(remote)], check=True)
    for key, value in (("user.email", "t@example.invalid"), ("user.name", "T")):
        subprocess.run(["git", "-C", str(remote), "config", key, value], check=True)
    subprocess.run(["git", "-C", str(remote), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(remote), "commit", "-qm", "seed"], check=True)

    half = _half_a_store(tmp_path)
    root = _node_with(tmp_path, work={
        "path": os.path.relpath(half, tmp_path / "code"),
        "repository": {"url": str(remote), "path": "docs/work/corelib"},
    })
    from tcw.store.fs import FsStoreProvisioner
    from tcw.store.base import RepositoryDeclaration
    FsStoreProvisioner(root, "work", RepositoryDeclaration(
        url=str(remote), path="docs/work/corelib")).ensure_available()

    problems = [str(f) for f in validate(root)]

    assert any(Path(half).as_posix() in p for p in problems), problems


# ── the shape of a TCW-owned YAML file ───────────────────────────────────────
#
# Pass (a) scans every `*.yaml` for syntax alone and must keep accepting any
# shape: `docs/work/dod.yaml` is a legitimate top-level list and an attachment
# may be anything a user likes. Alongside it, a file whose *name* is one TCW
# writes is reported when it is not a mapping — the case where an item reads as
# healthy on the board while its state file is not a state file at all.


def _item(root: Path, slug: str = "2026-09-11-real-item") -> Path:
    d = root / "docs" / "work" / "backlog" / slug
    d.mkdir(parents=True, exist_ok=True)
    (d / "state.yaml").write_text(f"slug: {slug}\ntitle: real item\n")
    return d


def test_an_owned_yaml_holding_a_falsy_non_mapping_is_reported(tmp_path):
    root = node(tmp_path)
    (_item(root) / "state.yaml").write_text("[]\n")

    problems = [str(f) for f in validate(root)]

    assert any("state.yaml" in p and "expected a mapping" in p for p in problems), problems


def test_an_owned_yaml_holding_a_truthy_non_mapping_is_reported(tmp_path, monkeypatch, capsys):
    root = node(tmp_path)
    (_item(root) / "state.yaml").write_text("- a\n")
    monkeypatch.chdir(root)

    assert main(["validate"]) == 1
    err = capsys.readouterr().err
    assert "docs/work/backlog/2026-09-11-real-item/state.yaml" in err, err
    assert "expected a mapping, found list" in err, err


def test_the_reported_path_is_named_once(tmp_path):
    """The problem string carries the node-relative path and not also the
    absolute one. Going through `load_yaml` would double it, since its message
    names the path too — which is the tell that the loop is parsing directly."""
    root = node(tmp_path)
    (_item(root) / "state.yaml").write_text("[]\n")

    problem = next(p for p in map(str, validate(root)) if "state.yaml" in p)

    assert problem.count("state.yaml") == 1, problem


def test_a_top_level_list_in_a_file_tcw_does_not_own_is_fine(tmp_path):
    """`dod.yaml` is TCW's own and is deliberately a list. So is an attachment
    a user parked next to an item. Neither is held to the mapping contract."""
    root = node(tmp_path)
    _item(root)
    (root / "docs" / "work" / "dod.yaml").write_text("- ships\n- is reviewed\n")
    (root / "docs" / "work" / "backlog" / "2026-09-11-real-item"
     / "attachment.yaml").write_text("- anything\n")

    assert validate(root) == []


def test_a_syntax_error_is_still_reported(tmp_path):
    """Parsing directly must not lose what the loop was already for."""
    root = node(tmp_path)
    (_item(root) / "state.yaml").write_text("slug: [unclosed\n")

    assert any("state.yaml" in p for p in map(str, validate(root)))


def test_a_duplicate_key_is_still_reported(tmp_path):
    """The unique-key loader is the other half of pass (a)."""
    root = node(tmp_path)
    (_item(root) / "state.yaml").write_text("slug: a\nslug: b\n")

    assert any("duplicate key" in p for p in map(str, validate(root)))


def test_every_yaml_name_tcw_writes_is_owned_or_deliberately_not(tmp_path):
    """The set is a judgment that drifts as record files are added, so it is
    checked against the YAML names the source mentions. Seven absences are
    deliberate: each is a file that is legitimately not a mapping, is never
    reached by this pass, or is no longer written at all — see
    `OWNED_YAML_NAMES` for why."""
    import re

    from tcw.store.fs import OWNED_YAML_NAMES

    source = Path(__file__).resolve().parents[1] / "tcw"
    written = {
        name
        for f in source.rglob("*.py")
        for name in re.findall(r'"([A-Za-z0-9_.-]+\.yaml)"', f.read_text(encoding="utf-8"))
    }

    assert written - OWNED_YAML_NAMES == {
        "dod.yaml",            # a top-level list by design
        "tcw-config.yaml",     # outside the scanned trees; `load_config` refuses it
        "capabilities.yaml",   # two valid shapes — a mapping and reconcile's list
        # The two per-store configs `extends` used to live in. Nothing writes
        # either one now that it is `<component>.extends` in the node config;
        # the literals survive only as `LEGACY_CONFIG_NAME`, which keeps each
        # store's former filename out of its own attachment listing and names
        # the file the component check reports when a copy is left at a store
        # root. A leftover copy is not a record of ours, so it is not held to
        # the mapping contract — `tcw validate`'s YAML scan still reports one
        # that will not parse, independently of this set.
        "config.yaml",
        ".config.yaml",
        # The TCW 3.x state files, named only so the walk and `tcw validate`
        # can say that a folder holding one needs `tcw migrate` (TCW-111
        # Design 2.6 row f). TCW never writes either one now.
        "meta.yaml",
        "item.yaml",
    }, written


# -- code spans located, not deleted (TCW-114 plan Step 11) ---------------------------

CODE_TEXTS = [
    "Example:\n\n```\n[x](tcw://test-project.capabilities/nope)\n```\n",
    "Write `[x](tcw://test-project.capabilities/nope)` in prose.",
    "strip fenced ```` ``` ```` then match `](tcw://…)` targets",
    "a [b](tcw://p.work/x) and `[c](tcw://p.work/y)` and\n~~~\n[d](tcw://p.work/z)\n~~~\n"
    "[e](tcw://p.work/w)",
    "``double `tick` span`` then [f](tcw://p.taxonomy/t)",
    "no code at all [g](tcw://p.capabilities/c)",
]


def _old_strip(md: str) -> str:
    """What `_strip_code` returned before TCW-114 replaced it."""
    from tcw.validate import _FENCE_RE, _INLINE_CODE_RE
    return _INLINE_CODE_RE.sub("", _FENCE_RE.sub("", md))


@pytest.mark.parametrize("text", CODE_TEXTS)
def test_the_text_outside_code_spans_is_what_stripping_left(text):
    from tcw.validate import code_spans
    spans = code_spans(text)
    outside, at = [], 0
    for start, end in spans:
        assert at <= start < end <= len(text)
        outside.append(text[at:start])
        at = end
    outside.append(text[at:])
    assert "".join(outside) == _old_strip(text)


def test_links_outside_code_give_positions_in_the_original_text():
    from tcw.validate import links_outside_code
    text = CODE_TEXTS[3]
    found = list(links_outside_code(text))
    assert [link.address for link in found] == ["tcw://p.work/x", "tcw://p.work/w"]
    assert all(text[link.start:link.end] == link.address for link in found)


def test_links_outside_code_yield_an_upper_case_scheme_as_written():
    """TCW-155: found in any case, with its position, and not put in lower
    case here (the parser reads it)."""
    from tcw.validate import links_outside_code
    text = "a [b](TCW://p.work/x) and `[c](Tcw://p.work/y)` and [d](Tcw://p.work/w)"
    found = list(links_outside_code(text))
    assert [link.address for link in found] == ["TCW://p.work/x", "Tcw://p.work/w"]
    assert all(text[link.start:link.end] == link.address for link in found)


# -- TCW-208: what is only not fetched, and what is wrong here --------------------


def _unfetched(root: Path, component: str, **extra) -> None:
    set_component_key(root, component, "path", "../nowhere")
    set_component_key(root, component, "repository",
                      {"url": "https://example.invalid/orchestrator.git", **extra})


@pytest.mark.parametrize("component", ["taxonomy", "capabilities", "work"])
def test_tcw208_a_path_into_a_project_not_here_falls_back_to_the_repository(
        tmp_path, component):
    """A work store kept in a planning project, with its repository as the
    other way to it (UC-4)."""
    from tests.projectfiles import config_file, write_config_file, write_manifest
    root = _node_with(tmp_path, work={})
    config = yaml.safe_load(config_file(root).read_text())
    config["parents"] = [{"id": "planning", "inherit": "none"}]
    write_config_file(config_file(root), yaml.safe_dump(config, sort_keys=False))
    write_manifest(root, {"planning": {"path": "../planning"}})
    _unfetched(root, component)
    set_component_key(root, component, "path", "tcw://planning.path/docs/store")
    found = [f for f in validate(root) if "has not been provisioned here" in f.message]
    assert [f.severity for f in found] == ["unresolved"], found
    assert "error" not in [f.severity for f in validate(root)]


@pytest.mark.parametrize("component", ["taxonomy", "capabilities", "work"])
def test_tcw208_a_fetched_repository_without_the_folder_is_an_error(tmp_path, component):
    """The clone is here, so its `repository.path` is what is wrong."""
    root = _node_with(tmp_path, work={})
    (tmp_path / "clone" / ".git").mkdir(parents=True)
    _unfetched(root, component, path="docs/mistyped", checkout="../clone")
    [found] = [f for f in validate(root) if "mistyped" in f.message]
    assert found.severity == "error", found
    assert "project provision" not in found.message, found


@pytest.fixture(params=["this Python", "Python 3.11"])
def any_python(request, monkeypatch):
    """The test on the Python that runs it, and with `Path`'s tests of a file
    answering as 3.11's and 3.12's do: they raise `PermissionError` for a path
    inside a folder that cannot be searched, where 3.14's answer False."""
    if request.param == "this Python":
        return

    def asking(kind):
        def ask(self, **_):
            try:
                return kind(os.stat(self).st_mode)
            except (FileNotFoundError, NotADirectoryError):
                return False
        return ask
    monkeypatch.setattr(Path, "is_dir", asking(stat.S_ISDIR))
    monkeypatch.setattr(Path, "is_file", asking(stat.S_ISREG))
    monkeypatch.setattr(Path, "exists", asking(lambda mode: True))


@pytest.mark.skipif(os.name == "nt" or getattr(os, "geteuid", lambda: 1)() == 0,
                    reason="needs a folder its own user cannot read")
def test_tcw208_a_path_that_cannot_be_read_is_an_error(tmp_path, any_python):
    root = _node_with(tmp_path, work={})
    _unfetched(root, "taxonomy")
    (tmp_path / "closed").mkdir()
    set_component_key(root, "taxonomy", "path", "../closed/taxonomy")
    (tmp_path / "closed").chmod(0)
    try:
        found = [f for f in validate(root) if "closed" in f.message]
    finally:
        (tmp_path / "closed").chmod(0o700)
    assert [f.severity for f in found] == ["error"], found


def test_tcw208_references_into_a_store_not_fetched_are_unresolved(tmp_path):
    """A capability's Subject and a link in a document, the taxonomy and the
    other axes alike: a fresh clone passes."""
    from tests.test_capabilities_rm import write_cap
    root = _node_with(tmp_path, work={})
    write_cap(root, "x/y", Status="Supported", Subject=["corelib.taxonomy/money"])
    folder = root / "docs" / "capabilities" / "x" / "y"
    (folder / "description.md").write_text(
        "See [money](tcw://corelib.taxonomy/money) and [it](tcw://corelib.work/i).\n")
    _unfetched(root, "taxonomy")
    _unfetched(root, "work")
    found = validate(root)
    assert {f.severity for f in found} == {"unresolved"}, found
    text = "\n".join(f.message for f in found)
    assert "Subject and Feature not checked" in text
    assert "tcw://corelib.taxonomy/money" in text and "tcw://corelib.work/i" in text


def test_tcw208_a_yaml_problem_does_not_make_an_unfetched_store_an_error(tmp_path):
    root = _node_with(tmp_path, work={})
    _unfetched(root, "taxonomy")
    broken = root / "docs" / "capabilities" / "x"
    broken.mkdir(parents=True)
    (broken / "tcw-capability.yaml").write_text("a: [\n")
    [found] = [f for f in validate(root) if "has not been provisioned here" in f.message]
    assert found.severity == "unresolved"


@pytest.mark.skipif(os.name == "nt" or getattr(os, "geteuid", lambda: 1)() == 0,
                    reason="needs a folder its own user cannot read")
@pytest.mark.parametrize("fetchable", [False, True])
@pytest.mark.parametrize("where", ["../closed", "../closed/store"])
@pytest.mark.parametrize("component", ["taxonomy", "capabilities", "work"])
def test_tcw208_an_unreadable_path_is_said_once(tmp_path, any_python, component, where,
                                                fetchable):
    """The store's folder itself, or one above it, with a repository declared
    beside it or without."""
    root = _node_with(tmp_path, work={})
    if fetchable:
        _unfetched(root, component)
    (tmp_path / "closed").mkdir()
    set_component_key(root, component, "path", where)
    (tmp_path / "closed").chmod(0)
    try:
        found = [f for f in validate(root) if "closed" in f.message]
    finally:
        (tmp_path / "closed").chmod(0o700)
    assert [f.severity for f in found if f.severity == "error"] == ["error"], found


CLOSED = pytest.mark.skipif(
    os.name == "nt" or getattr(os, "geteuid", lambda: 1)() == 0,
    reason="needs a folder its own user cannot read")


@CLOSED
def test_tcw208_a_default_store_that_cannot_be_looked_at_is_an_error(tmp_path, any_python):
    """With `docs/` closed every store reads as absent, which is a sound state:
    without this the run would pass, having checked nothing."""
    root = _node_with(tmp_path, work={})
    (root / "docs").chmod(0)
    try:
        found = validate(root)
    finally:
        (root / "docs").chmod(0o700)
    assert [(f.severity, f.where) for f in found if "cannot be read" in f.message] == [
        ("error", f"docs/{c}") for c in ("taxonomy", "capabilities", "work")], found


@CLOSED
def test_tcw208_no_conversion_is_recorded_for_records_nobody_could_see(tmp_path, any_python):
    from tcw.convert_records import plan
    root = _node_with(tmp_path, work={})
    (root / "docs" / "taxonomy").mkdir(parents=True, exist_ok=True)
    for closed, refused in ((root / "docs", 2), (root / "docs" / "taxonomy", 1)):
        closed.chmod(0)
        try:
            conversion = plan(root, "front-matter")
        finally:
            closed.chmod(0o700)
        assert len([r for r in conversion.refusals if "cannot be read" in r]) == refused


@CLOSED
@pytest.mark.parametrize("component", ["taxonomy", "capabilities", "work"])
def test_tcw208_a_closed_default_store_is_said_once(tmp_path, any_python, component):
    """The folder is there, and what is in it cannot be listed."""
    root = _node_with(tmp_path, work={})
    folder = root / "docs" / component
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(0)
    try:
        found = validate(root)
    finally:
        folder.chmod(0o700)
    assert [(f.severity, f.where) for f in found] == [("error", f"docs/{component}")], found


@CLOSED
@pytest.mark.parametrize("mode", [0, 0o444])
@pytest.mark.parametrize("configured", [False, True])
def test_tcw208_a_closed_taxonomy_is_said_once_beside_a_subject(
        tmp_path, any_python, mode, configured):
    """What it holds is unknown, so no Subject is called a dangling one. With
    mode 444 its names can be listed and nothing in it can be looked at."""
    root = _node_with(tmp_path, work={})
    folder = root / "terms" if configured else root / "docs" / "taxonomy"
    if configured:
        config = yaml.safe_load(config_file(root).read_text())
        config["taxonomy"] = {"path": "terms"}
        write_config_file(config_file(root), yaml.safe_dump(config, sort_keys=False))
    (folder / "money").mkdir(parents=True)
    (folder / "money" / "tcw-taxonomy.yaml").write_text(
        "tcw-version: 4.0.0\nname: money\nkind: Vocabulary\n")
    (folder / "money" / "description.md").write_text("T\n")
    pay = root / "docs" / "capabilities" / "pay"
    pay.mkdir(parents=True)
    (pay / "tcw-capability.yaml").write_text(
        "tcw-version: 4.0.0\nname: pay\nStatus: Supported\nSubject: [corelib.taxonomy/money]\n")
    (pay / "description.md").write_text("T\n")
    folder.chmod(mode)
    try:
        notes = []
        found = [f for f in validate(root, notes=notes) if f.severity == "error"]
    finally:
        folder.chmod(0o700)
    assert len(found) == 1 and "cannot be read" in found[0].message, found
    assert any("Subject and Feature" in n for n in notes), notes


@pytest.mark.parametrize("component", ["taxonomy", "capabilities", "work"])
def test_tcw208_a_malformed_repository_beside_an_absent_project_is_an_error(
        tmp_path, component):
    """The run ended there with one line about the project."""
    root = _node_with(tmp_path, work={})
    config = yaml.safe_load(config_file(root).read_text())
    config["parents"] = [{"id": "away", "inherit": "none"}]
    config[component] = {"path": "tcw://away.path/docs/x", "repository": {"url": 5}}
    write_config_file(config_file(root), yaml.safe_dump(config, sort_keys=False))
    write_manifest(root, {"away": {"path": "../away"}})
    assert [f for f in validate(root) if f.severity == "error"
            and f"{component}.repository" in f.message]


@CLOSED
def test_tcw208_a_fetch_is_planned_into_a_folder_that_cannot_be_looked_at(
        tmp_path, any_python):
    from tcw.store.fs import FsStoreProvisioner, declared_repository
    root = _node_with(tmp_path, work={})
    _unfetched(root, "taxonomy", checkout=str(tmp_path / "closed" / "clone"))
    (tmp_path / "closed").mkdir()
    declaration, _ = declared_repository(root, "taxonomy")
    (tmp_path / "closed").chmod(0)
    try:
        result = FsStoreProvisioner(root, "taxonomy", declaration).ensure_available(
            dry_run=True)
    finally:
        (tmp_path / "closed").chmod(0o700)
    assert result.action == "planned"


@CLOSED
@pytest.mark.parametrize("component", ["taxonomy", "capabilities"])
def test_tcw208_a_checkout_that_cannot_be_looked_at_is_not_fetched(tmp_path, any_python,
                                                                    component):
    root = _node_with(tmp_path, work={})
    _unfetched(root, component, checkout=str(tmp_path / "closed" / "clone"))
    (tmp_path / "closed").mkdir()
    (tmp_path / "closed").chmod(0)
    try:
        found = validate(root)
    finally:
        (tmp_path / "closed").chmod(0o700)
    assert {f.severity for f in found} == {"unresolved"}, found


@pytest.mark.parametrize("component", ["taxonomy", "capabilities", "work"])
def test_tcw208_a_folder_in_the_clones_place_is_not_called_the_clone(tmp_path, component):
    root = _node_with(tmp_path, work={})
    (tmp_path / "clone").mkdir()
    _unfetched(root, component, path="docs/store", checkout="../clone")
    [found] = [f for f in validate(root) if "clone" in f.message]
    assert found.severity == "error", found
    assert "is not a clone" in found.message and "up to date" not in found.message


@pytest.mark.parametrize("component", ["taxonomy", "capabilities", "work"])
def test_tcw208_another_projects_checkout_does_not_count_as_fetched(
        tmp_path, monkeypatch, component):
    """Spec D6: it may be at another commit, and the store can still be fetched."""
    from tcw.store.project import FsProjectRegistry
    root = _node_with(tmp_path, work={})
    _unfetched(root, component, path="docs/elsewhere")
    (tmp_path / "planning").mkdir()
    asked = []
    monkeypatch.setattr(FsProjectRegistry, "checkout_of",
                        lambda self, url: asked.append(url) or tmp_path / "planning")
    found = [f for f in validate(root) if "has not been provisioned here" in f.message]
    assert asked and [f.severity for f in found] == ["unresolved"], found


def test_tcw208_a_blocker_in_a_store_not_fetched_is_unresolved(tmp_path):
    from tests.projectfiles import connect_projects, write_manifest
    from tests.statefiles import ITEM_STATE, write_state
    root = _node_with(tmp_path, work={})
    other = tmp_path / "other"
    other.mkdir()
    subprocess.run(["git", "init", "-q", str(other)], check=True)
    init(["work"], other, "other")
    _unfetched(other, "work")
    connect_projects(root, "children", "other")
    write_manifest(root, {"other": "../other"})
    connect_projects(other, "parent", "corelib", inherit="none")
    write_manifest(other, {"corelib": "../code"})
    folder = root / "docs" / "work" / "2026-01-01-x"
    folder.mkdir(parents=True)
    write_state(folder / ITEM_STATE, yaml.safe_dump(
        {"title": "X", "stage": "spec",
         "blocked-by": ["other.work/2026-01-01-y"]}))
    [found] = [f for f in validate(root) if "other.work/2026-01-01-y" in f.message]
    assert found.severity == "unresolved" and "not been fetched" in found.message, found


# -- TCW-254: the advice of `tcw project new` ----------------------------------------


@pytest.mark.parametrize("component", ["taxonomy", "capabilities"])
def test_tcw254_project_new_does_not_advise_a_fetch_that_would_be_refused(
        tmp_path, component):
    """The clone is here without the folder: provisioning refuses it too."""
    root = _node_with(tmp_path, work={})
    (tmp_path / "clone" / ".git").mkdir(parents=True)
    _unfetched(root, component, path="docs/mistyped", checkout="../clone")
    with pytest.raises(ValueError, match="mistyped") as caught:
        init([component], root)
    assert "project provision" not in str(caught.value)


@pytest.mark.parametrize("component", ["taxonomy", "capabilities"])
def test_tcw254_project_new_still_advises_fetching_what_is_not_here(tmp_path, component):
    root = _node_with(tmp_path, work={})
    _unfetched(root, component)
    with pytest.raises(ValueError, match="run `tcw project provision` to fetch it"):
        init([component], root)
