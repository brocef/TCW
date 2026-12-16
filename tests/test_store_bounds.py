"""Store containment — a store id never names a file outside its own store.

`_safe_store_id` closes every *syntactic* escape (`..`, absolute paths, NUL).
These tests close the *filesystem* one: a symlink planted inside a store is
lexically clean, so the join lands wherever it points. See the item spec at
`docs/work/active/2026-07-30-resolve-taxonomy-refs-against-symlinks-not-just-lexically/`.

Every fixture is a real `git init` repository: a repository precondition runs
inside `_write_entry`, so a write into a non-repository fails there rather than
at the containment guard, which would make these tests pass for the wrong
reason.
"""

import os
import subprocess
from pathlib import Path

import pytest

from tcw.store.fs import FsCapabilitiesStore, FsTaxonomyStore, write_sentinel
from tcw.errors import TcwError
from tcw.object_folders import object_paths
from tests.statefiles import write_state, CAPABILITY_STATE, TAXONOMY_STATE


def _repo(tmp_path, name="repo"):
    """A git repository with all three component trees scaffolded.

    `write_sentinel` is what makes it a *node*: without `tcw-config.yaml` the
    project registry refuses it, and every test here would fail on the fixture
    rather than on the behavior under test.
    """
    root = tmp_path / name
    for component in ("taxonomy", "capabilities", "work"):
        (root / "docs" / component).mkdir(parents=True)
    for status in ("inbox", "backlog", "active", "review", "completed", "discarded"):
        (root / "docs" / "work" / status).mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "t"], check=True)
    write_sentinel(root, name)
    return root


# ── the helper itself ────────────────────────────────────────────────────────

@pytest.mark.parametrize("store_cls", [FsTaxonomyStore, FsCapabilitiesStore])
def test_within_store_exists_on_every_store_class(tmp_path, store_cls):
    """One case per class is what proves the `cached_property` resolves for
    all."""
    root = _repo(tmp_path)
    store = store_cls.open(root)
    assert store._within_store(store.root / "ordinary-child") is True


def test_within_store_rejects_a_sibling_reached_through_a_symlink(tmp_path):
    root = _repo(tmp_path)
    (root / "docs" / "capabilities" / "secret").mkdir()
    (root / "docs" / "taxonomy" / "link").symlink_to("../capabilities/secret")
    store = FsTaxonomyStore.open(root)
    assert store._within_store(store.root / "link" / "victim") is False


def test_within_store_allows_a_path_that_does_not_exist_yet(tmp_path):
    """Non-strict `resolve()` resolves the existing prefix and appends the rest,
    so the helper is usable on a write target as well as a read."""
    root = _repo(tmp_path)
    store = FsTaxonomyStore.open(root)
    assert store._within_store(store.root / "not" / "created" / "yet") is True


def test_within_store_never_raises_on_a_symlink_loop(tmp_path):
    """The requirement is "does not raise", not a particular verdict.

    A loop raises `RuntimeError` on Python < 3.13 — not an `OSError` — and
    since 3.13 raises nothing at all, returning the path unresolved. Pinning
    the verdict would pin a Python-version detail; every read through a loop
    fails with ELOOP regardless, and every caller stats before reading.
    """
    root = _repo(tmp_path)
    (root / "docs" / "taxonomy" / "loop-a").symlink_to("loop-b")
    (root / "docs" / "taxonomy" / "loop-b").symlink_to("loop-a")
    store = FsTaxonomyStore.open(root)
    assert store._within_store(store.root / "loop-a" / "child") in (True, False)


def test_within_store_rejects_a_sibling_root_sharing_a_name_prefix(tmp_path):
    """`/a/store-other` must not read as inside `/a/store`."""
    root = _repo(tmp_path)
    (root / "docs" / "taxonomy-other").mkdir()
    store = FsTaxonomyStore.open(root)
    assert store._within_store(root / "docs" / "taxonomy-other" / "x") is False


def test_within_store_accepts_a_store_opened_through_a_symlinked_spelling(tmp_path):
    """A checkout reached through a symlinked ancestor must keep working.

    Asserted with an explicit fixture rather than inferred from the suite
    passing under `tmp_path`: pytest hands over an already-physical path, so a
    green suite proves nothing about symlinked roots.
    """
    _repo(tmp_path, "real")
    link = tmp_path / "link"
    link.symlink_to("real")
    store = FsTaxonomyStore.open(link)
    assert store._within_store(store.root / "alpha") is True


# ── resource containment: the files *inside* an in-store folder ──────────────
#
# A folder can be legitimately inside the store while a file inside it is a
# symlink pointing out. Every directory-level guard passes, and the external
# file is read in full. The work store already gets this treatment for a
# symlinked `state.yaml`; these are the symmetric cases for the other two.

def _outside(root, name, text):
    """A file outside every store, for a planted symlink to point at."""
    d = root.parent / "outside"
    d.mkdir(exist_ok=True)
    # Through `write_state`, so a state file planted here is one the stores
    # would read if they followed the symlink.
    write_state(d / name, text)
    return d / name


def test_taxonomy_node_with_a_symlinked_meta_does_not_resolve(tmp_path):
    root = _repo(tmp_path)
    target = _outside(root, TAXONOMY_STATE, "kind: Vocabulary\nname: Stolen\n")
    d = root / "docs" / "taxonomy" / "victim"
    d.mkdir()
    (d / TAXONOMY_STATE).symlink_to(target)
    (d / "description.md").write_text("body")
    assert FsTaxonomyStore.open(root).get_local("victim") is None


def test_capability_node_with_a_symlinked_meta_does_not_resolve(tmp_path):
    root = _repo(tmp_path)
    target = _outside(root, CAPABILITY_STATE, "name: Stolen\nStatus: Supported\n")
    d = root / "docs" / "capabilities" / "victim"
    d.mkdir()
    (d / CAPABILITY_STATE).symlink_to(target)
    (d / "description.md").write_text("body")
    assert FsCapabilitiesStore.open(root).get_local("victim") is None


def test_a_symlinked_description_reads_empty_not_external(tmp_path):
    """The node still resolves — its meta is real — but the external body must
    not appear in it."""
    root = _repo(tmp_path)
    target = _outside(root, "description.md", "SECRET BODY")
    d = root / "docs" / "capabilities" / "partly"
    d.mkdir()
    write_state(d / CAPABILITY_STATE, "name: Partly\nStatus: Supported\n")
    (d / "description.md").symlink_to(target)
    cap = FsCapabilitiesStore.open(root).get_local("partly")
    assert cap is not None
    assert "SECRET BODY" not in (cap.body or "")


def test_an_in_store_node_still_reads_normally(tmp_path):
    """The control. Without it, a broken fixture is indistinguishable from a
    working guard — every assertion above is about something *not* happening."""
    root = _repo(tmp_path)
    d = root / "docs" / "capabilities" / "ordinary"
    d.mkdir()
    write_state(d / CAPABILITY_STATE, "name: Ordinary\nStatus: Supported\n")
    (d / "description.md").write_text("REAL BODY")
    cap = FsCapabilitiesStore.open(root).get_local("ordinary")
    assert cap is not None and cap.name == "Ordinary"
    assert "REAL BODY" in cap.body


# ── writes must not land outside the store ───────────────────────────────────

def _plant(root, component="taxonomy", link="link", to="../capabilities/secret"):
    """A planted directory symlink, with a node already sitting behind it."""
    (root / "docs" / "capabilities" / "secret").mkdir(parents=True, exist_ok=True)
    (root / "docs" / component / "alpha").mkdir(parents=True, exist_ok=True)
    # Native separators: Windows cannot follow a link whose target holds `/`.
    (root / "docs" / component / "alpha" / link).symlink_to(
        Path("..", to), target_is_directory=True)
    return root / "docs" / "capabilities" / "secret"


def test_taxonomy_add_through_a_symlinked_parent_writes_nothing_outside(tmp_path):
    root = _repo(tmp_path)
    secret = _plant(root)
    store = FsTaxonomyStore.open(root)
    # A symbolic link is never a term, so the parent is not found (TCW-111
    # choice 9: exit 4).
    with pytest.raises(TcwError, match="no such term"):
        store.add("Planted", slug="planted", parent="alpha/link")
    assert not (secret / "planted").exists()


def test_taxonomy_list_does_not_advertise_a_symlinked_entry(tmp_path):
    root = _repo(tmp_path)
    secret = _plant(root)
    (secret / "victim").mkdir()
    write_state(secret / "victim" / TAXONOMY_STATE, "kind: Vocabulary\nname: Victim\n")
    store = FsTaxonomyStore.open(root)
    slugs = [t.slug for t in store.list_all(local_only=True)]
    assert "alpha/link" not in slugs
    # The listing is the walk's (TCW-111 Design 2.5), which never enters a
    # folder reached through a symbolic link.
    assert not any(p.startswith("alpha/link") for p in object_paths(store.root, "taxonomy"))


@pytest.mark.parametrize("target", ["../../capabilities/secret", "loop"],
                         ids=["written with /", "a loop"])
def test_a_link_that_cannot_be_followed_does_not_stop_the_listing(tmp_path, target):
    """One link the system cannot follow is passed over, as a dangling link
    is, and the listing goes on. On Windows a target written with `/` is one
    (`[WinError 123]`, TCW-234 Goal 3); on every system a link to itself is
    one (`ELOOP` on macOS and Linux). `_plant` writes its targets with the
    system's own separator, so this test is the one that sees a `/`."""
    root = _repo(tmp_path)
    (root / "docs" / "capabilities" / "secret").mkdir(parents=True)
    alpha = root / "docs" / "taxonomy" / "alpha"
    alpha.mkdir(parents=True)
    write_state(alpha / TAXONOMY_STATE, "kind: Vocabulary\nname: Alpha\n")
    link = alpha / "link"
    try:
        os.symlink(target if target != "loop" else str(link), link,
                   target_is_directory=True)
    except OSError as error:        # Windows without the right to make links
        pytest.skip(f"cannot make a symbolic link here: {error}")
    store = FsTaxonomyStore.open(root)
    slugs = [t.slug for t in store.list_all(local_only=True)]
    assert "alpha" in slugs and "alpha/link" not in slugs


def test_taxonomy_validation_resources_refuses_an_escaping_ref(tmp_path):
    root = _repo(tmp_path)
    secret = _plant(root)
    (secret / "victim").mkdir()
    write_state(secret / "victim" / TAXONOMY_STATE, "kind: Vocabulary\nname: Victim\n")
    store = FsTaxonomyStore.open(root)
    assert store._validation_resources("alpha/link/victim") == []


# ── capabilities: listing, write target, targeted check ──────────────────────

def _cap_link(root, target_has_meta=True):
    """`docs/capabilities/link -> ../../outside`, with a capability behind it.

    The symlink must resolve to a folder that *itself* holds a tcw-capability.yaml, or
    `rglob` — which never descends a symlinked directory — hides it from
    `list_all` today too, and the test passes on the unfixed tree.
    """
    outside = root / "outside"
    outside.mkdir(exist_ok=True)
    if target_has_meta:
        write_state(outside / CAPABILITY_STATE,
            "name: Outside\nStatus: Supported\n")
        (outside / "description.md").write_text("OUTSIDE BODY")
    (root / "docs" / "capabilities" / "link").symlink_to(Path("../../outside"), target_is_directory=True)
    return outside


def test_capabilities_list_does_not_advertise_a_symlinked_entry(tmp_path):
    root = _repo(tmp_path)
    _cap_link(root)
    store = FsCapabilitiesStore.open(root)
    assert "link" not in [c.path for c in store.list_all(local_only=True)]
    assert "link" not in object_paths(store.root, "capabilities")


def test_capabilities_set_through_a_symlink_mutates_nothing_outside(tmp_path):
    root = _repo(tmp_path)
    outside = _cap_link(root)
    before = (outside / CAPABILITY_STATE).read_bytes()
    store = FsCapabilitiesStore.open(root)
    with pytest.raises(TcwError):
        store.set("link", {"Status": "Omitted"})
    assert (outside / CAPABILITY_STATE).read_bytes() == before


def test_capabilities_add_through_a_symlink_creates_nothing_outside(tmp_path):
    root = _repo(tmp_path)
    outside = _cap_link(root, target_has_meta=False)
    store = FsCapabilitiesStore.open(root)
    with pytest.raises(TcwError):
        store.add("link/planted", name="Planted")
    assert not (outside / "planted").exists()


def test_capabilities_validation_resources_refuses_an_escaping_ref(tmp_path):
    root = _repo(tmp_path)
    _cap_link(root)
    store = FsCapabilitiesStore.open(root)
    assert store._validation_resources("link") == []


# ── work store: a symlinked state.yaml, not a symlinked item folder ──────────
#
# `Path.rglob` does not descend into a symlinked *directory*, so a symlinked
# item folder is already invisible. A symlink *named* `state.yaml` sitting in
# an ordinary in-store item folder matches the glob by name, and its parent is
# then accepted as an item folder.


# ── work store: resources inside a legitimately discovered item ──────────────
#
# `_item_dirs` bounds *discovery* via state.yaml. An ordinary item with a real
# state.yaml can still hold a symlinked artifact or sidecar, and every read of
# those follows the link out of the store.

def _item_with_symlinked_artifact(root):
    outside = root / "outside"
    outside.mkdir(exist_ok=True)
    (outside / "spec.md").write_text("OUTSIDE SPEC")
    d = root / "docs" / "work" / "backlog" / "2026-08-20-victim"
    d.mkdir(parents=True)
    (d / "state.yaml").write_text(
        "slug: 2026-08-20-victim\ntitle: Victim\nstatus: backlog\ntype: task\n")
    (d / "spec.md").symlink_to("../../../../outside/spec.md")
    return d


