import os
import subprocess
from pathlib import Path

import pytest
import yaml

from tcw.store.base import RefError, Term
from tcw.store.fs import FsCapabilitiesStore, heading_slug, write_sentinel
from tcw.errors import TcwError
from tests.fullids import fid
from tests.projectfiles import write_config, write_manifest
from tests.statefiles import read_state, write_state, CAPABILITY_STATE, TAXONOMY_STATE


def node(tmp_path: Path, name: str = "repo") -> Path:
    root = tmp_path / name
    (root / "docs" / "capabilities").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "t"], check=True)
    write_sentinel(root, name)          # mark it a node for CLI (find_component_project) tests
    return root


def connect(parent: Path, child: Path) -> None:
    write_config(parent, f"id: {parent.name}\nchildren:\n- {child.name}\n")
    write_manifest(parent, {child.name: f"../{child.name}"})
    write_config(child, f"id: {child.name}\nparents:\n- {parent.name}\n")
    write_manifest(child, {parent.name: f"../{parent.name}"})


def write_cap(root: Path, path: str, body: str = "", **meta) -> None:
    """Write a folder-model capability node (tcw-capability.yaml + description.md)."""
    d = root / "docs" / "capabilities" / path
    d.mkdir(parents=True, exist_ok=True)
    m = {"name": path.rsplit("/", 1)[-1].replace("-", " ").title()}
    m.update(meta)
    write_state(d / CAPABILITY_STATE, yaml.safe_dump(m, sort_keys=False, allow_unicode=True))
    (d / "description.md").write_text(body)


def T(slug: str) -> str:
    """A taxonomy entry of the project `repo`, as a record stores it."""
    return fid("repo", "taxonomy", slug)


def C(path: str) -> str:
    """A capability of the project `repo`, as a record stores it."""
    return fid("repo", "capabilities", path)


class StubTax:
    """Minimal TaxonomyStore of the project `repo` for the cross-component
    Subject check: it inherits nothing."""
    project_id = "repo"

    def __init__(self, *known):
        self.known = set(known)

    def has_own(self, slug):
        return self.get_local(slug) is not None

    def get_local(self, slug):
        return Term(slug, slug) if slug in self.known else None


class FeatureTax(StubTax):
    def __init__(self):
        self.terms = {
            "user": Term("user", "User", kind="Vocabulary"),
            "user-authentication": Term("user-authentication", "User Authentication",
                                        kind="Feature", vocabulary=[T("user")]),
        }

    def get_local(self, slug):
        return self.terms.get(slug)


def test_cli_path_prints_resolved_store_root_and_reserves_command(tmp_path, monkeypatch,
                                                                  capsys):
    from tcw.cli import main
    root = node(tmp_path)
    write_cap(root, "path", name="Path capability", Status="Supported")
    monkeypatch.chdir(root)

    assert main(["capabilities", "path"]) == 0
    output = capsys.readouterr()
    assert output.out == f"{(root / 'docs/capabilities').resolve()}\n"
    assert output.err == ""

    assert main(["capabilities", "show", "path"]) == 0
    assert "Path capability" in capsys.readouterr().out


def test_cli_path_outside_capabilities_node_prints_no_path(tmp_path, monkeypatch, capsys):
    from tcw.cli import main
    monkeypatch.chdir(tmp_path)

    assert main(["capabilities", "path"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "no capabilities store here" in output.err


# ── add + collision ──────────────────────────────────────────────────────────

def test_add_creates_folder_without_an_id(tmp_path):
    """TCW-112 Design 5: a capability's path is its only identity, so `add`
    writes no `id` (AC 23)."""
    root = node(tmp_path)
    st = FsCapabilitiesStore.open(root)
    cap = st.add("routes/login", name="Sign in")
    assert cap.path == "routes/login"
    state = read_state(root / "docs/capabilities/routes/login/tcw-capability.yaml")
    assert "id" not in state and state["name"] == "Sign in"
    assert (root / "docs/capabilities/routes/login/description.md").is_file()
    assert st.get_view("routes/login").status == "Missing"        # default status


def test_modified_timestamp_includes_declared_capability_docs(tmp_path):
    root = node(tmp_path)
    st = FsCapabilitiesStore.open(root)
    st.add("routes/login", name="Sign in")
    folder = root / "docs/capabilities/routes/login"
    meta_path = folder / CAPABILITY_STATE
    meta = yaml.safe_load(meta_path.read_text())
    meta["appendedDocs"] = ["guide.md"]
    write_state(meta_path, yaml.safe_dump(meta, sort_keys=False))
    guide = folder / "guide.md"
    guide.write_text("Extra context\n")
    os.utime(meta_path, (100, 100))
    os.utime(folder / "description.md", (200, 200))
    os.utime(guide, (300, 300))

    # Reopened: a store builds its view once (TCW-112 Design 1.4), and the
    # files were changed by hand behind it.
    st = FsCapabilitiesStore.open(root)
    assert st.get_view("routes/login").modified == "1970-01-01T00:05:00Z"


def test_add_refuses_duplicate(tmp_path):
    st = FsCapabilitiesStore.open(node(tmp_path))
    st.add("components/footer")
    with pytest.raises(TcwError):
        st.add("components/footer")


# ── path resolution + list/search ────────────────────────────────────────────

def small_tree(tmp_path):
    root = node(tmp_path)
    write_cap(root, "routes/login", "User signs in.", Status="Supported")
    write_cap(root, "api/auth/login", "Auth endpoint.", Status="Supported")
    write_cap(root, "components/button", "Common.", Status="Supported")
    return root


def test_resolution_by_path(tmp_path):
    st = FsCapabilitiesStore.open(small_tree(tmp_path))
    assert st.get_view("routes/login").path == "routes/login"
    assert st.get_view("api/auth/login").path == "api/auth/login"     # nested
    assert st.get_view("routes/nope") is None


def test_list_search(tmp_path):
    st = FsCapabilitiesStore.open(small_tree(tmp_path))
    paths = {c.path for c in st.list_all()}
    assert {"routes/login", "api/auth/login", "components/button"} <= paths
    routes = st.list_all(namespace="routes")
    assert routes and all(c.path.startswith("routes") for c in routes)
    assert any(c.path == "routes/login" for c in st.search("signs in"))


def test_grouping_dir_is_not_a_capability(tmp_path):
    # `api/` is a pure grouping parent (no tcw-capability.yaml); only `api/auth/login` is a cap.
    st = FsCapabilitiesStore.open(small_tree(tmp_path))
    paths = {c.path for c in st.list_all()}
    assert "api" not in paths and "api/auth" not in paths


def test_capability_can_also_be_a_grouping_parent(tmp_path):
    root = node(tmp_path)
    write_cap(root, "web", "Browse.", Status="Supported")
    write_cap(root, "web/editing", "Edit.", Status="Supported")
    st = FsCapabilitiesStore.open(root)
    paths = {c.path for c in st.list_all()}
    assert {"web", "web/editing"} <= paths


def test_heading_slug():
    assert heading_slug("Sign in with Google") == "sign-in-with-google"
    assert heading_slug("401: Invalid credentials") == "401-invalid-credentials"


# ── multi-valued Subject ─────────────────────────────────────────────────────

def test_subject_multivalued(tmp_path):
    root = node(tmp_path)
    write_cap(root, "x", Status="Supported", Subject=["a", "b"])
    cap = FsCapabilitiesStore.open(root).get_view("x")
    assert cap.fields["Subject"] == ["a", "b"]


def test_set_subject_comma_replaces(tmp_path):
    st = FsCapabilitiesStore.open(node(tmp_path))
    st.add("x")
    cap = st.set("x", {"Subject": "a,b,c"})
    assert cap.fields["Subject"] == [T("a"), T("b"), T("c")]


def test_check_resolves_each_subject(tmp_path):
    root = node(tmp_path)
    write_cap(root, "x", Status="Supported", Subject=[T("user"), T("ghost")])
    problems = [str(f) for f in FsCapabilitiesStore.open(root).check(taxonomy=StubTax("user"))]
    assert any("Subject" in p and "ghost" in p for p in problems)
    assert not any("Subject" in p and "/user'" in p for p in problems)


# ── check: each failure class ────────────────────────────────────────────────

def test_check_clean(tmp_path):
    root = small_tree(tmp_path)
    write_cap(root, "roles/admin", Status="Supported")
    write_cap(root, "routes/profile", "Profile.", Status="Supported",
              Subject=T("user"), Roles=C("roles/admin"))
    assert FsCapabilitiesStore.open(root).check(taxonomy=StubTax("user")) == []


def test_check_dangling_superseded(tmp_path):
    root = node(tmp_path)
    write_cap(root, "routes/old", Status="Supported",
              Lifecycle="Deprecated", **{"Superseded by": C("routes/ghost")})
    assert any("Superseded by" in p for p in map(str, FsCapabilitiesStore.open(root).check()))


def test_check_bad_subject_ref(tmp_path):
    root = node(tmp_path)
    write_cap(root, "routes/x", Status="Supported", Subject=T("nope/missing"))
    problems = [str(f) for f in FsCapabilitiesStore.open(root).check(taxonomy=StubTax("user"))]
    assert any("Subject" in p and "dangling" in p for p in problems)


def test_check_feature_ref_ok(tmp_path):
    root = node(tmp_path)
    write_cap(root, "routes/x", Status="Supported", Feature=T("user-authentication"))
    assert FsCapabilitiesStore.open(root).check(taxonomy=FeatureTax()) == []


def test_check_bad_feature_ref(tmp_path):
    root = node(tmp_path)
    write_cap(root, "routes/x", Status="Supported", Feature=T("user"))
    problems = [str(f) for f in FsCapabilitiesStore.open(root).check(taxonomy=FeatureTax())]
    assert any("Feature" in p and "expected Feature" in p for p in problems)


def test_check_3x_feature_ref_names_tcw_migrate(tmp_path):
    """A stored id-path is a 3.x value (TCW-110 Design 5.2): reported, never
    read as an id-path that could be ambiguous."""
    root = node(tmp_path)
    write_cap(root, "routes/x", Status="Supported", Feature="user-authentication")
    problems = [str(f) for f in FsCapabilitiesStore.open(root).check(taxonomy=FeatureTax())]
    assert any("Feature → 'user-authentication' is a TCW 3.x reference" in p
               and "tcw migrate" in p for p in problems), problems


def test_check_unknown_field(tmp_path):
    root = node(tmp_path)
    write_cap(root, "routes/x", Status="Supported", Bogus="y")
    assert any("unknown field" in p for p in map(str, FsCapabilitiesStore.open(root).check()))


def test_check_missing_required_when_field(tmp_path):
    root = node(tmp_path)
    write_cap(root, "routes/x", Status="Partial")
    assert any("Partial requires Gaps" in p for p in map(str, FsCapabilitiesStore.open(root).check()))


def test_check_unresolved_role_slug(tmp_path):
    root = node(tmp_path)
    write_cap(root, "routes/x", Status="Supported", Roles=C("roles/ghost"))
    assert any("Roles" in p for p in map(str, FsCapabilitiesStore.open(root).check()))


def test_check_accepts_a_capability_with_no_id(tmp_path):
    """TCW-112 Design 5: there is no opaque `id`, so none is required."""
    root = node(tmp_path)
    d = root / "docs/capabilities/x"
    d.mkdir(parents=True)
    write_state(d / CAPABILITY_STATE, "name: X\nStatus: Supported\n")
    (d / "description.md").write_text("")
    assert FsCapabilitiesStore.open(root).check() == []


def test_check_accepts_an_id_that_is_the_folders_name(tmp_path):
    root = node(tmp_path)
    write_cap(root, "x", id="x", Status="Supported")
    assert FsCapabilitiesStore.open(root).check() == []


def test_check_reports_an_opaque_id(tmp_path):
    """TCW-112 Design 5: a 3.x `id: cap-…` is not the folder's name, and is
    reported at the state file."""
    root = node(tmp_path)
    write_cap(root, "x", id="cap-abc123", Status="Supported")
    problems = list(map(str, FsCapabilitiesStore.open(root).check()))
    assert problems == [
        "error: docs/capabilities/x/tcw-capability.yaml: id 'cap-abc123' is not its "
        "folder's name, 'x'; an object's ID is its folder's name, so remove id or set "
        "it to 'x'"], problems


def test_check_with_taxonomy(tmp_path):
    """A Subject naming a real term is no finding (the old `capabilities
    check` command is now part of `tcw validate`)."""
    from tcw.store.fs import FsTaxonomyStore
    root = node(tmp_path)
    (root / "docs" / "taxonomy" / "user").mkdir(parents=True)
    write_state(root / "docs" / "taxonomy" / "user" / TAXONOMY_STATE, "name: User\n")
    write_cap(root, "routes/x", Status="Supported", Subject=T("user"))
    assert FsCapabilitiesStore.open(root).check(FsTaxonomyStore.open(root)) == []


# ── drift (unreviewed inherited + shipped-but-Missing) ───────────────────────

def test_cli_drift_flags_unreviewed_inherited(tmp_path, monkeypatch, capsys):
    from tcw.cli import main
    base = node(tmp_path, "base")
    write_cap(base, "auth/login", Status="Supported")
    child = node(tmp_path, "child")
    connect(base, child)
    monkeypatch.chdir(child)
    assert main(["capabilities", "drift"]) == 1
    out = capsys.readouterr().out
    assert "unreviewed" in out and "base.capabilities/auth/login" in out


def test_cli_drift_clean_after_override(tmp_path, monkeypatch, capsys):
    from tcw.cli import main
    base = node(tmp_path, "base")
    write_cap(base, "auth/login", Status="Supported")
    child = node(tmp_path, "child")
    connect(base, child)
    FsCapabilitiesStore.open(child).set("auth/login", {"Status": "Omitted"})
    monkeypatch.chdir(child)
    assert main(["capabilities", "drift"]) == 0
    assert capsys.readouterr().out == ""          # clean prints nothing


def test_cli_drift_flags_shipped_but_missing(tmp_path, monkeypatch, capsys):
    from tcw.cli import main
    from tcw.store.fs import FsWorkStore, init
    root = node(tmp_path)
    init(["work"], root)
    write_cap(root, "auth/login", Status="Missing")
    FsCapabilitiesStore.open(root).set("auth/login",
                                       {"Planning doc": "2026-01-01-ship-login"})
    st = FsWorkStore.open(root)
    slug = st.create("Ship login", created="2026-01-01").slug
    # Rename the item to the referenced slug is overkill; point Planning doc at it.
    FsCapabilitiesStore.open(root).set("auth/login", {"Planning doc": slug})
    st.start(slug)
    st.complete(slug, "done", dod_ack=[], force=True)
    monkeypatch.chdir(root)
    assert main(["capabilities", "drift"]) == 1
    assert "shipped-missing" in capsys.readouterr().out


def _external_completed_planning_item(tmp_path: Path) -> tuple[Path, str]:
    """A capabilities node whose work store lives in a *second* git repository,
    with a completed item wired to a still-Missing capability."""
    from tcw.store.fs import FsWorkStore, init
    root = node(tmp_path)
    store_repo = node(tmp_path, "store-repo")
    init(["work"], root, "repo", work_path=store_repo / "work")
    write_cap(root, "auth/login", Status="Missing")
    st = FsWorkStore.open(root)
    slug = st.create("Ship login", created="2026-01-01").slug
    FsCapabilitiesStore.open(root).set("auth/login", {"Planning doc": slug})
    st.start(slug)
    st.complete(slug, "done", dod_ack=[], force=True)
    return root, slug


@pytest.mark.parametrize("with_decoy", [False, True])
def test_cli_drift_reads_completed_item_from_external_store(
        tmp_path, monkeypatch, capsys, with_decoy):
    from tcw.cli import main
    root, slug = _external_completed_planning_item(tmp_path)
    if with_decoy:
        (root / "docs" / "work").mkdir(parents=True)
    monkeypatch.chdir(root)

    assert main(["capabilities", "drift"]) == 1
    output = capsys.readouterr().out
    assert "shipped-missing" in output
    assert slug in output


def test_cli_drift_ignores_a_discarded_planning_doc(tmp_path, monkeypatch, capsys):
    """`shipped-missing` asks "did it ship?", not "is it closed?". A discarded
    item's capability is *supposed* to stay Missing — flagging it was a false
    positive before `discarded` existed, when every closure landed in completed/."""
    from tcw.cli import main
    from tcw.store.fs import FsWorkStore, init
    root = node(tmp_path)
    init(["work"], root)
    write_cap(root, "auth/login", Status="Missing")
    st = FsWorkStore.open(root)
    slug = st.create("Ship login", created="2026-01-01").slug
    FsCapabilitiesStore.open(root).set("auth/login", {"Planning doc": slug})
    st.complete(slug, "wontfix", dod_ack=[], force=True)
    assert FsWorkStore.open(root).get(slug).status == "discarded"
    monkeypatch.chdir(root)
    assert main(["capabilities", "drift"]) == 0
    assert capsys.readouterr().out == ""          # clean prints nothing


def test_cli_drift_active_planning_doc_not_flagged(tmp_path, monkeypatch, capsys):
    from tcw.cli import main
    from tcw.store.fs import FsWorkStore, init
    root = node(tmp_path)
    init(["work"], root)
    write_cap(root, "auth/login", Status="Missing")
    st = FsWorkStore.open(root)
    slug = st.create("Ship login", created="2026-01-01").slug
    FsCapabilitiesStore.open(root).set("auth/login", {"Planning doc": slug})
    st.start(slug)                                   # active, not completed
    monkeypatch.chdir(root)
    assert main(["capabilities", "drift"]) == 0


# ── drift does not depend on which machine is asking ──────────────────────────
#
# `completed/` and `discarded/` are gitignored, and resolving an item *moves* its
# folder there rather than deleting it — so the folder is present for whoever ran
# the transition and reaches no other clone. Answering "did this ship?" from
# `get()` therefore answered differently depending on who asked, and the silent
# direction was under-reporting: `drift` exited 0 with "no capability drift" in
# CI and in every colleague's clone. The tombstone is the same answer from a
# source that travels.


def _shipped_capability(tmp_path: Path, resolution: str = "done") -> tuple[Path, str]:
    """A Missing capability whose `Planning doc` names an item resolved as
    `resolution`, with the item's resolved folder still on disk."""
    from tcw.store.fs import FsWorkStore, init
    root = node(tmp_path)
    init(["work"], root)
    write_cap(root, "auth/login", Status="Missing")
    st = FsWorkStore.open(root)
    slug = st.create("Ship login", created="2026-01-01").slug
    FsCapabilitiesStore.open(root).set("auth/login", {"Planning doc": slug})
    if resolution == "done":
        # `(backlog, completed)` is not a legal transition for a plain item —
        # only a discard may close straight from backlog.
        st.start(slug)
    st.complete(slug, resolution, dod_ack=[], force=True)
    return root, slug


def _make_it_a_fresh_clone(root: Path, slug: str) -> None:
    """Remove the resolved item's folder, which is what every other checkout
    sees: the folder is gitignored, so it never arrived there at all."""
    import shutil
    from tcw.store.fs import FsWorkStore
    st = FsWorkStore.open(root)
    for status in ("completed", "discarded"):
        target = st.root / status / slug
        if target.exists():
            shutil.rmtree(target)
            return
    raise AssertionError(f"{slug} is in no resolved folder; the fixture is wrong")


def test_cli_drift_reports_a_shipped_item_whose_folder_is_gone(
        tmp_path, monkeypatch, capsys):
    """Spec criterion 1. The capability's work shipped; the only thing missing is
    the folder, which was never going to be here."""
    from tcw.cli import main
    root, slug = _shipped_capability(tmp_path)
    _make_it_a_fresh_clone(root, slug)
    monkeypatch.chdir(root)

    assert main(["capabilities", "drift"]) == 1
    out = capsys.readouterr().out
    assert "shipped-missing" in out and "auth/login" in out


def test_cli_drift_gives_the_same_verdict_either_side_of_the_ignore_rule(
        tmp_path, monkeypatch, capsys):
    """Spec criterion 2, and the criterion this whole item exists for.

    Asserts the two runs are *equal* rather than re-asserting the value: the
    defect was never a wrong answer, it was two different answers to the same
    question at the same commit, and equality is what says so.
    """
    from tcw.cli import main
    root, slug = _shipped_capability(tmp_path)
    monkeypatch.chdir(root)

    here_code = main(["capabilities", "drift"])
    here_out = capsys.readouterr().out

    _make_it_a_fresh_clone(root, slug)

    clone_code = main(["capabilities", "drift"])
    clone_out = capsys.readouterr().out

    assert (here_code, here_out) == (clone_code, clone_out)


def test_cli_drift_still_ignores_a_discarded_item_whose_folder_is_gone(
        tmp_path, monkeypatch, capsys):
    """Spec criterion 3. The distinction `drift` makes on purpose — "did it
    ship?", not "is it closed?" — has to survive being answered from the record
    rather than from the folder, or this fix trades a false negative for the
    false positive the command was already careful to avoid."""
    from tcw.cli import main
    root, slug = _shipped_capability(tmp_path, resolution="wontfix")
    _make_it_a_fresh_clone(root, slug)
    monkeypatch.chdir(root)

    assert main(["capabilities", "drift"]) == 0
    assert capsys.readouterr().out == ""          # clean prints nothing


def test_cli_drift_is_silent_when_the_record_kept_no_resolution(
        tmp_path, monkeypatch, capsys):
    """Spec criterion 4. A backfilled record often has no resolution, because
    whoever backfilled it did not know one. Reporting on that would mean guessing
    that unknown means shipped, and the requester chose silence over ever calling
    abandoned work shipped."""
    from tcw.cli import main
    from tcw.store.fs import init
    root = node(tmp_path)
    init(["work"], root)
    write_cap(root, "auth/login", Status="Missing")
    FsCapabilitiesStore.open(root).set("auth/login",
                                       {"Planning doc": "2026-01-01-long-gone"})
    monkeypatch.chdir(root)
    assert main(["work", "tombstone", "add", "2026-01-01-long-gone"]) == 0
    capsys.readouterr()

    assert main(["capabilities", "drift"]) == 0
    assert capsys.readouterr().out == ""          # clean prints nothing


def test_cli_drift_ignores_a_planning_doc_naming_a_slug_that_never_existed(
        tmp_path, monkeypatch, capsys):
    """Drift never reads a `Planning doc` field (TCW-69). The field is retired
    for writing (TCW-73 Design 8.6), so the record carries it as 2.x left it."""
    from tcw.cli import main
    from tcw.store.fs import init
    root = node(tmp_path)
    init(["work"], root)
    write_cap(root, "auth/login", Status="Missing", **{"Planning doc": "2026-01-01-never-was"})
    monkeypatch.chdir(root)

    assert main(["capabilities", "drift"]) == 0
    assert capsys.readouterr().out == ""          # clean prints nothing


def test_cli_drift_no_work_node_no_error(tmp_path, monkeypatch, capsys):
    from tcw.cli import main
    root = node(tmp_path)                             # capabilities only, no work
    write_cap(root, "auth/login", Status="Missing", **{"Planning doc": "whatever"})
    monkeypatch.chdir(root)
    assert main(["capabilities", "drift"]) == 0       # degrades to silence


def test_drift_does_not_affect_check(tmp_path):
    base = node(tmp_path, "base")
    write_cap(base, "auth/login", Status="Supported")
    child = node(tmp_path, "child")
    connect(base, child)
    assert FsCapabilitiesStore.open(child).check() == []   # unreviewed ≠ structural fault


# ── set (the ledger-flip affordance) ──────────────────────────────────────────

def test_set_updates_status(tmp_path):
    root = node(tmp_path)
    st = FsCapabilitiesStore.open(root)
    st.add("auth/google", name="Sign in with Google", body="User clicks the Google button.")
    cap = st.set("auth/google", {"Status": "Supported"})
    assert cap.status == "Supported"
    assert "User clicks the Google button." in (
        root / "docs/capabilities/auth/google/description.md").read_text()


def test_set_inserts_new_field(tmp_path):
    st = FsCapabilitiesStore.open(node(tmp_path))
    st.add("auth/google", name="Sign in with Google", body="User clicks.")
    st.set("auth/google", {"Gaps": "no refresh tokens"})
    cap = st.get_view("auth/google")
    assert cap.fields.get("Gaps") == "no refresh tokens"
    assert cap.body.startswith("User clicks")


def test_set_refuses_a_retired_field_and_keeps_an_existing_one(tmp_path):
    """TCW-73 Design 8.6: `Planning doc` and `Tracker` cannot be written, and
    a write of other fields leaves a 2.x line in place for the migration."""
    from tcw.errors import UsageError
    root = node(tmp_path)
    write_cap(root, "auth/google", Status="Missing", Tracker="X-1")
    st = FsCapabilitiesStore.open(root)
    for key in ("Planning doc", "Tracker"):
        with pytest.raises(UsageError):
            st.set("auth/google", {key: "x"})
    st.set("auth/google", {"Status": "Supported"})
    assert st.get_view("auth/google").fields["Tracker"] == "X-1"


def test_set_clears_field_with_none(tmp_path):
    st = FsCapabilitiesStore.open(node(tmp_path))
    st.add("x")
    st.set("x", {"Priority": "P1"})
    assert st.get_view("x").fields.get("Priority") == "P1"
    st.set("x", {"Priority": None})
    assert "Priority" not in st.get_view("x").fields


def test_set_rejects_invalid_status_and_unknown_field(tmp_path):
    st = FsCapabilitiesStore.open(node(tmp_path))
    st.add("routes/login", name="Sign in")
    with pytest.raises(TcwError):
        st.set("routes/login", {"Status": "Broken"})
    with pytest.raises(TcwError):
        st.set("routes/login", {"Frobnicate": "x"})


def test_set_dangling_path_errors(tmp_path):
    root = node(tmp_path)
    with pytest.raises(TcwError):
        FsCapabilitiesStore.open(root).set("routes/nope", {"Status": "Supported"})


def test_remove(tmp_path):
    st = FsCapabilitiesStore.open(node(tmp_path))
    st.add("x")
    st.remove("x")
    assert st.get_view("x") is None


def test_cli_set_not_rewritten_to_show(tmp_path, monkeypatch, capsys):
    root = node(tmp_path)
    monkeypatch.chdir(root)
    from tcw.cli import main
    FsCapabilitiesStore.open(root).add("routes/login", name="Sign in")
    assert main(["capabilities", "set", "routes/login", "--status", "Supported"]) == 0
    assert capsys.readouterr().out == ""
    assert FsCapabilitiesStore.open(root).get_view("routes/login").status == "Supported"


def test_cli_set_inherited_path(tmp_path, monkeypatch, capsys):
    """The reporter's transcript (issue #3): `set` must accept every path
    `show` accepts, materializing the override itself."""
    base = node(tmp_path, "base")
    FsCapabilitiesStore.open(base).add("moderation/report-content",
                                       name="Report content", status="Supported")
    child = node(tmp_path, "child")
    connect(base, child)
    monkeypatch.chdir(child)
    from tcw.cli import main

    assert main(["capabilities", "set", "base.capabilities/moderation/report-content",
                 "--status", "Missing"]) == 0
    assert capsys.readouterr().out == ""
    assert FsCapabilitiesStore.open(child).get_view(
        "moderation/report-content").status == "Missing"
    assert FsCapabilitiesStore.open(base).get_view(
        "moderation/report-content").status == "Supported"


def test_cli_set_of_a_path_two_parents_hold_is_not_ambiguous(tmp_path, monkeypatch, capsys):
    """TCW-112 Design 3.6: the load order decides the path, so `set` of it
    overrides the capability the view shows; the other parent's is not in the
    path's chain, and `set` of it is refused (Design 4.2)."""
    for name in ("one", "two"):
        FsCapabilitiesStore.open(node(tmp_path, name)).add("x/thing", name="Thing")
    child = node(tmp_path, "child")
    write_config(child,
        "id: child\nparents:\n"
        "- id: one\n  inherit: [capabilities]\n"
        "- id: two\n  inherit: [capabilities]\n"
    )
    write_manifest(child, {"one": "../one", "two": "../two"})
    shown = FsCapabilitiesStore.open(child).get_view("x/thing").full_id
    other = "two" if shown.project == "one" else "one"
    monkeypatch.chdir(child)
    from tcw.cli import main

    assert main(["capabilities", "set", "x/thing", "--status", "Supported"]) == 0
    cap = FsCapabilitiesStore.open(child).get_view("x/thing")
    assert (cap.owner, cap.status, cap.overrides) == ("child", "Supported", shown)
    capsys.readouterr()
    assert main(["capabilities", "set", f"{other}.capabilities/x/thing",
                 "--status", "Missing"]) == 3
    assert f"belongs to project '{other}', and 'child' does not inherit it" in \
        capsys.readouterr().err
    assert FsCapabilitiesStore.open(child).get_view("x/thing").status == "Supported"

def test_the_capabilities_store_has_no_attachment_surface_to_regress(tmp_path):
    """Why spec criterion 12 has only a taxonomy half.

    The 3.x `_entry_reserved` named the files in a node folder that were not
    attachments, per store — taxonomy reserved `config.yaml`, capabilities
    `.config.yaml`. The obvious worry when `extends` left those files was that
    changing the reservation would move the attachment surface underneath
    someone. Since TCW-111 attachments are read only from `resources/`, so no
    name needs reserving; and on the capabilities side the surface never
    existed anyway: `_capability` throws the
    attachment list away (`tcw/store/fs.py`, `meta, description, _attachments =
    self._load_entry(d)`) and `Capability` has no field to hold it. Composition
    reads `prependedDocs`/`appendedDocs` **by name from meta**, never from the
    filtered listing.

    Pinned rather than argued, because "it cannot regress" is a claim about code
    that could stop being true the moment `Capability` grows an attachments
    field — at which point this test fails and someone re-reads the reasoning.
    """
    from dataclasses import fields as dataclass_fields
    from tcw.store.base import Capability

    assert "attachments" not in {f.name for f in dataclass_fields(Capability)}

    root = node(tmp_path, "repo")
    st = FsCapabilitiesStore.open(root)
    st.add("billing/refund", "Refund")
    d = root / "docs" / "capabilities" / "billing" / "refund"
    (d / "config.yaml").write_text("not a store config; just a file\n")
    (d / "resources").mkdir()
    (d / "resources" / "extra.md").write_text("appended text")
    yaml_path = d / CAPABILITY_STATE
    meta = yaml.safe_load(yaml_path.read_text())
    meta["appendedDocs"] = ["resources/extra.md"]
    write_state(yaml_path, yaml.safe_dump(meta, sort_keys=False))

    cap = FsCapabilitiesStore.open(root).get_view("billing/refund")
    assert cap is not None
    assert "appended text" in cap.body          # read by name, not by listing
    assert "not a store config" not in cap.body  # the stray file is simply inert


# -- TCW-198: a status that requires a field --------------------------------------


@pytest.mark.parametrize("fields, problems", [
    ({"Status": "Partial"}, ["Partial requires Gaps"]),
    ({"Status": "Partial", "Gaps": "x"}, []),
    ({"Status": "Blocked"}, ["Blocked requires Blocked by"]),
    ({"Status": "Blocked", "Blocked by": "r.capabilities/a"}, []),
    ({"Status": "Supported"}, []),
    ({}, []),
])
def test_status_requirement_problems(fields, problems):
    from tcw.store.base import status_requirement_problems
    assert status_requirement_problems(fields) == problems


def _assert_nothing_left_behind(root: Path, path: str) -> None:
    assert not (root / "docs" / "capabilities" / path).exists()


@pytest.mark.parametrize("path, status, fields, message, option", [
    ("a", "Partial", None, "Partial requires Gaps", "--field 'Gaps=<what is missing>'"),
    ("b", "Blocked", None, "Blocked requires Blocked by",
     "--field 'Blocked by=<capability>'"),
    ("d", "Partial", {"Gaps": None}, "Partial requires Gaps",
     "--field 'Gaps=<what is missing>'"),
    ("e", "Missing", {"Status": "Partial"}, "Partial requires Gaps",
     "--field 'Gaps=<what is missing>'"),
])
def test_add_refuses_a_status_without_the_field_it_requires(tmp_path, path, status, fields,
                                                            message, option):
    from tcw.errors import UsageError
    root = node(tmp_path)
    with pytest.raises(UsageError) as raised:
        FsCapabilitiesStore.open(root).add(path, status=status, fields=fields)
    assert str(raised.value) == f"{message}: give it with {option}; nothing was written"
    _assert_nothing_left_behind(root, path)


def test_add_writes_a_status_given_the_field_it_requires(tmp_path):
    root = node(tmp_path)
    store = FsCapabilitiesStore.open(root)
    store.add("c", status="Partial", fields={"Gaps": "x"})
    store.add("f", status="Blocked", fields={"Blocked by": "c"})
    assert read_state(root / "docs" / "capabilities" / "c" / CAPABILITY_STATE)["Gaps"] == "x"
    assert read_state(root / "docs" / "capabilities" / "f" / CAPABILITY_STATE)["Blocked by"] \
        == fid("repo", "capabilities", "c")
    assert not any("requires" in str(p) for p in FsCapabilitiesStore.open(root).check())


def test_add_with_allow_incomplete_writes_the_record(tmp_path):
    root = node(tmp_path)
    FsCapabilitiesStore.open(root).add("e", status="Partial", allow_incomplete=True)
    assert read_state(root / "docs" / "capabilities" / "e" / CAPABILITY_STATE)["Status"] == "Partial"
    assert any("Partial requires Gaps" in str(p)
               for p in FsCapabilitiesStore.open(root).check())
