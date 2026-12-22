"""`rename` and `move` of terms and capabilities (TCW-114 Design 5, 6, 8;
AC 15 to AC 21, AC 25's tree half; plan Step 19)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys

import pytest
import yaml

from tcw.move import OTHER_PROJECTS

from tests.objectcli import findings, item, obj, project, tcw  # noqa: F401
from tests.statefiles import CAPABILITY_STATE, TAXONOMY_STATE, write_state


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.parts}


def changed_lines(before: bytes, after: bytes) -> list[tuple[str, str]]:
    a, b = before.decode().splitlines(), after.decode().splitlines()
    assert len(a) == len(b)
    return [(x, y) for x, y in zip(a, b) if x != y]


# -- AC 15 ---------------------------------------------------------------------------


def make_taxonomy(tmp_path):
    root = project(tmp_path, "demo", work={})
    obj(root, "taxonomy", "vocab", name="Vocab", kind="Vocabulary")
    obj(root, "taxonomy", "invoice", name="Invoice", kind="Vocabulary")
    obj(root, "taxonomy", "invoice/refund", name="Refund", kind="Vocabulary",
        parent="demo.taxonomy/invoice")
    obj(root, "taxonomy", "pay", name="Pay", kind="Feature",
        relatesTo=["demo.taxonomy/invoice"], vocabulary=["demo.taxonomy/invoice/refund"])
    obj(root, "capabilities", "cli", name="CLI", Status="Supported")
    obj(root, "capabilities", "cli/x", name="X", Status="Supported",
        parent="demo.capabilities/cli", Subject=["demo.taxonomy/invoice/refund"])
    (root / "docs/capabilities/cli/x/description.md").write_text(
        "About [refunds](tcw://demo.taxonomy/invoice/refund).\n", newline="\n")
    folder = item(root, "2026-10-22-a")
    (folder / "capabilities.yaml").write_text(
        "taxonomy: {changed: [demo.taxonomy/invoice]}\n", newline="\n")
    return root


@pytest.fixture
def taxonomy(tmp_path):
    return make_taxonomy(tmp_path)


def test_the_closing_line_follows_the_json(taxonomy):
    """TCW-202 AC 2: with --json and both streams in one pipe, the JSON object
    comes first and the closing line last."""
    result = subprocess.run([sys.executable, "-m", "tcw.cli", "taxonomy", "rename", "invoice",
                             "bill", "--json"], cwd=taxonomy, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", timeout=120)
    assert result.returncode == 0, result.stdout
    lines = result.stdout.splitlines()
    assert lines[-1] == OTHER_PROJECTS, result.stdout
    start = lines.index("{")
    answer = json.loads("\n".join(lines[start:-1]))
    assert "demo.taxonomy/invoice" in [m["from"] for m in answer["moved"]]


def test_ac15_a_taxonomy_rename_rewrites_every_reference(tcw, taxonomy):
    assert tcw(["validate"], taxonomy).code == 0
    before = snapshot(taxonomy)
    name = tcw(["taxonomy", "show", "invoice", "--json"], taxonomy).out
    result = tcw(["taxonomy", "rename", "invoice", "bill"], taxonomy)
    assert result.code == 0, result.err
    assert result.out.splitlines() == [
        "demo.taxonomy/invoice -> demo.taxonomy/bill",
        "demo.taxonomy/invoice/refund -> demo.taxonomy/bill/refund"]
    after = snapshot(taxonomy)
    refund = "docs/taxonomy/bill/refund/" + TAXONOMY_STATE
    assert changed_lines(before["docs/taxonomy/invoice/refund/" + TAXONOMY_STATE],
                         after[refund]) == [("parent: demo.taxonomy/invoice",
                                             "parent: demo.taxonomy/bill")]
    pay = "docs/taxonomy/pay/" + TAXONOMY_STATE
    assert len(changed_lines(before[pay], after[pay])) == 2
    cap = "docs/capabilities/cli/x/" + CAPABILITY_STATE
    assert changed_lines(before[cap], after[cap]) == [
        ("- demo.taxonomy/invoice/refund", "- demo.taxonomy/bill/refund")]
    assert after["docs/capabilities/cli/x/description.md"] == (
        b"About [refunds](tcw://demo.taxonomy/bill/refund).\n")
    assert after["docs/work/2026-10-22-a/capabilities.yaml"] == (
        b"taxonomy: {changed: [demo.taxonomy/bill]}\n")
    def named(out: str) -> str:
        answer = yaml.safe_load(out)
        return (answer.get("term") or answer)["name"]
    assert named(tcw(["taxonomy", "show", "bill", "--json"], taxonomy).out) == named(name)
    assert tcw(["validate"], taxonomy).code == 0

    moved = tcw(["taxonomy", "move", "bill/refund", "--top"], taxonomy)
    assert moved.code == 0, moved.err
    assert moved.out.splitlines() == ["demo.taxonomy/bill/refund -> demo.taxonomy/refund"]
    assert "warning" not in moved.err
    state = yaml.safe_load((taxonomy / "docs/taxonomy/refund" / TAXONOMY_STATE).read_text())
    assert state["parent"] == "demo.taxonomy/bill"
    assert "demo.taxonomy/refund" in (taxonomy / "docs/taxonomy/pay" /
                                      TAXONOMY_STATE).read_text()
    checked = tcw(["validate"], taxonomy)
    assert checked.code == 0, checked.out


def test_a_rename_onto_a_case_variant_names_the_folder_as_spelled(tcw, taxonomy):
    """`pay` is there: renaming to `PAY` is refused naming `pay`, the folder
    that is in the way, not the spelling typed."""
    before = snapshot(taxonomy)
    result = tcw(["taxonomy", "rename", "invoice", "PAY"], taxonomy)
    assert result.code == 3, result.err
    assert "docs/taxonomy/pay already exists" in result.err
    assert snapshot(taxonomy) == before


TOP = "is already at the top of the store; nothing was changed"


@pytest.mark.parametrize("argv,said", [
    (["taxonomy", "move", "invoice", "--top"], f"demo.taxonomy/invoice {TOP}"),
    (["taxonomy", "move", "invoice", "--top", "--json"], f"demo.taxonomy/invoice {TOP}"),
    (["taxonomy", "move", "invoice/refund", "--into", "invoice"],
     "demo.taxonomy/invoice/refund is already in invoice; nothing was changed"),
    (["taxonomy", "move", "invoice/refund", "--into", "demo.taxonomy/invoice"],
     "demo.taxonomy/invoice/refund is already in invoice; nothing was changed"),
    (["capabilities", "move", "cli", "--top"], f"demo.capabilities/cli {TOP}"),
    (["capabilities", "move", "cli/x", "--into", "cli"],
     "demo.capabilities/cli/x is already in cli; nothing was changed"),
])
def test_a_move_to_where_the_object_already_is_says_so(tcw, taxonomy, argv, said):
    """TCW-144: a move that names the place the object is already in is
    refused in words about where it is, not with a rename's "already has
    that name"."""
    before = snapshot(taxonomy)
    result = tcw(argv, taxonomy)
    assert result.code == 3, result.err
    assert said in result.err
    assert "already has that name" not in result.err
    assert snapshot(taxonomy) == before


def tree(root):
    """Every file's bytes and every folder, by its name as the disk lists
    it, so a folder made empty, or spelled differently, is a change."""
    return {p.relative_to(root).as_posix(): (p.read_bytes() if p.is_file() else None)
            for p in sorted(root.rglob("*")) if ".git" not in p.parts}


SPELLED = "letter case counts in an id-path, so give it as"


def auth_and_web(root):
    # Not `Cli`: on a disk that ignores case, `obj`'s mkdir would write into
    # the fixture's `cli`.
    obj(root, "capabilities", "Auth", name="Auth", Status="Supported")
    obj(root, "capabilities", "Web", name="Web", Status="Supported")


@pytest.mark.parametrize("argv,said", [
    (["capabilities", "move", "Web", "--into", "auth"],
     "'auth' in auth is spelled Auth here (docs/capabilities/Auth); letter case "
     "counts in an id-path, so give it as Auth"),
    (["capabilities", "move", "cli/x", "--into", "CLI"],
     "'CLI' in CLI is spelled cli here (docs/capabilities/cli)"),
    (["taxonomy", "move", "vocab", "--into", "INVOICE"],
     "'INVOICE' in INVOICE is spelled invoice here (docs/taxonomy/invoice)"),
    (["taxonomy", "move", "vocab", "--into", "demo.taxonomy/Invoice"],
     "'Invoice' in demo.taxonomy/Invoice is spelled invoice here"),
    (["taxonomy", "move", "pay", "--into", "INVOICE/stuff"],
     "'INVOICE' in INVOICE/stuff is spelled invoice here"),
    (["taxonomy", "move", "invoice/refund", "--into", "Invoice"],
     "'Invoice' in Invoice is spelled invoice here (docs/taxonomy/invoice)"),
])
def test_into_a_folder_spelled_in_other_letter_case_is_refused(tcw, taxonomy, argv, said):
    """TCW-180: a part of `--into` that matches an existing folder only when
    letter case is ignored is refused (exit 3) before anything is written,
    naming the folder as spelled. Before, it was taken for a new folder: on
    a disk that ignores case the object landed in the existing folder while
    the printed identifier kept the typed spelling. No disk probe and no
    skip: the decision reads the folder's listing, so both kinds of disk
    give the same answer."""
    auth_and_web(taxonomy)
    before = tree(taxonomy)
    result = tcw(argv, taxonomy)
    assert result.code == 3, result.err
    assert said in result.err
    assert SPELLED in result.err
    assert "docs/taxonomy/Invoice/refund" not in result.err
    assert result.out == ""
    assert tree(taxonomy) == before


def test_into_a_file_spelled_in_other_letter_case_is_refused_without_a_retry(
        tcw, taxonomy):
    """TCW-180: an entry matching the part only when case is ignored that is
    a file, not a folder, is refused too, and the message does not tell the
    user to give the file's spelling, since that move could not make the
    folder either."""
    (taxonomy / "docs/capabilities/Notes").write_text("")
    auth_and_web(taxonomy)
    before = tree(taxonomy)
    result = tcw(["capabilities", "move", "Web", "--into", "notes"], taxonomy)
    assert result.code == 3, result.err
    assert ("'notes' in notes differs only in letter case from the file Notes "
            "here (docs/capabilities/Notes)") in result.err
    assert SPELLED not in result.err
    assert result.out == ""
    assert tree(taxonomy) == before


def test_into_a_folder_spelled_as_on_disk_still_moves(tcw, taxonomy):
    auth_and_web(taxonomy)
    result = tcw(["capabilities", "move", "Web", "--into", "Auth"], taxonomy)
    assert result.code == 0, result.err
    assert result.out.splitlines() == [
        "demo.capabilities/Web -> demo.capabilities/Auth/Web"]
    assert "docs/capabilities/Auth/Web" in tree(taxonomy)


def test_ac15_the_renamed_terms_own_id_follows(tcw, taxonomy):
    path = taxonomy / "docs/taxonomy/invoice" / TAXONOMY_STATE
    path.write_text(path.read_text() + "id: invoice\n")
    assert tcw(["taxonomy", "rename", "invoice", "bill"], taxonomy).code == 0
    assert "id: bill" in (taxonomy / "docs/taxonomy/bill" / TAXONOMY_STATE).read_text()


def test_ac15_a_failed_folder_move_is_finished_by_running_again(tcw, taxonomy,
                                                                 monkeypatch):
    import tcw.object_folders as folders
    real = folders.os.rename

    def rename(a, b):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(folders.os, "rename", rename)
    result = tcw(["taxonomy", "rename", "invoice", "bill"], taxonomy)
    assert result.code == 1, result.err
    assert "demo.taxonomy/bill" in (taxonomy / "docs/taxonomy/pay" /
                                    TAXONOMY_STATE).read_text()
    assert (taxonomy / "docs/taxonomy/invoice").is_dir()
    assert "run the same command again" in result.err
    monkeypatch.setattr(folders.os, "rename", real)
    before = snapshot(taxonomy)
    again = tcw(["taxonomy", "rename", "invoice", "bill"], taxonomy)
    assert again.code == 0, again.err
    assert "rewrote" not in again.err
    after = snapshot(taxonomy)
    assert {k.replace("/bill", "/invoice"): v for k, v in after.items()} == before


# -- AC 16 ---------------------------------------------------------------------------


def make_capabilities(tmp_path):
    root = project(tmp_path, "demo", work={})
    obj(root, "capabilities", "cli", name="CLI", Status="Supported")
    obj(root, "capabilities", "cli/x", name="X", Status="Supported")
    obj(root, "capabilities", "cli/x/z", name="Z", Status="Supported")
    obj(root, "capabilities", "roles", name="Roles", Status="Supported")
    obj(root, "capabilities", "roles/admin", name="Admin", Status="Supported")
    obj(root, "capabilities", "cli/y", name="Y", Status="Supported",
        **{"Superseded by": "demo.capabilities/cli/x",
           "Blocked by": "demo.capabilities/cli/x/z",
           "Roles": ["!demo.capabilities/roles/admin"]})
    return root


@pytest.fixture
def caps(tmp_path):
    return make_capabilities(tmp_path)


def y_state(root):
    return yaml.safe_load((root / "docs/capabilities/cli/y" / CAPABILITY_STATE).read_text())


def test_ac16_capabilities_rename_and_a_refused_move(tcw, caps):
    result = tcw(["capabilities", "rename", "cli/x", "w"], caps)
    assert result.code == 0, result.err
    assert len(result.out.splitlines()) == 2
    state = y_state(caps)
    assert state["Superseded by"] == "demo.capabilities/cli/w"
    assert state["Blocked by"] == "demo.capabilities/cli/w/z"
    assert tcw(["validate"], caps).code == 0
    result = tcw(["capabilities", "rename", "roles/admin", "owner"], caps)
    assert result.code == 0, result.err
    assert y_state(caps)["Roles"] == ["!demo.capabilities/roles/owner"]
    before = snapshot(caps)
    result = tcw(["capabilities", "move", "roles/owner", "--into", "cli"], caps)
    assert result.code == 3, result.err
    assert "Roles" in result.err and "cli/y" in result.err
    assert snapshot(caps) == before
    assert tcw(["validate"], caps).code == 0


# -- AC 17 ---------------------------------------------------------------------------


@pytest.fixture
def inherited(tmp_path):
    from tests.projectfiles import connect_projects, write_manifest
    core = project(tmp_path, "core", work={})
    app = project(tmp_path, "app", work={})
    obj(core, "capabilities", "cli", name="CLI", Status="Supported")
    obj(core, "capabilities", "cli/x", name="X", Status="Supported")
    obj(core, "capabilities", "cli/v", name="V", Status="Supported")
    connect_projects(app, "parent", "core")
    write_manifest(app, {"core": "../core"})
    obj(app, "capabilities", "cli/x", Status="Stable")
    obj(app, "capabilities", "cli/y", name="Y", Status="Supported")
    obj(app, "capabilities", "work", name="Work", Status="Supported")
    return app, core


def test_ac17_an_override_is_not_moved(tcw, inherited):
    app, _ = inherited
    before = snapshot(app)
    result = tcw(["capabilities", "move", "cli/x", "--into", "work"], app)
    assert result.code == 3, result.err
    assert "core.capabilities/cli/x" in result.err
    assert snapshot(app) == before


def test_an_override_already_at_the_top_says_it_is_already_there(tcw, inherited):
    """TCW-144: the no-op is reported before the override rule (check g)."""
    app, _ = inherited
    obj(app, "capabilities", "cli", Status="Stable")
    before = snapshot(app)
    result = tcw(["capabilities", "move", "cli", "--top"], app)
    assert result.code == 3, result.err
    assert f"app.capabilities/cli {TOP}" in result.err
    assert snapshot(app) == before


def test_ac17_a_move_does_not_make_an_override(tcw, inherited):
    app, _ = inherited
    before = snapshot(app)
    result = tcw(["capabilities", "rename", "cli/y", "v"], app)
    assert result.code == 3, result.err
    assert "core.capabilities/cli/v" in result.err
    assert snapshot(app) == before


def test_ac17_an_ancestor_not_here_stops_with_exit_7(tcw, inherited):
    app, core = inherited
    shutil.rmtree(core)
    result = tcw(["capabilities", "rename", "cli/y", "v"], app)
    assert result.code == 7, result.err


# -- AC 19, AC 20 ------------------------------------------------------------------------


def test_ac19_an_unreadable_capability_stops_a_taxonomy_rename(tcw, taxonomy):
    path = taxonomy / "docs/capabilities/cli/x" / CAPABILITY_STATE
    path.write_text("tcw-version: banana\n" + path.read_text().split("\n", 1)[1])
    before = snapshot(taxonomy)
    result = tcw(["taxonomy", "rename", "invoice", "bill"], taxonomy)
    assert result.code == 1, result.err
    assert "cli/x/" + CAPABILITY_STATE in result.err
    assert snapshot(taxonomy) == before


def test_ac19_an_unreadable_capabilities_yaml_stops_a_rename(tcw, caps):
    folder = item(caps, "2026-10-22-a")
    (folder / "capabilities.yaml").write_text("new: [unclosed\n")
    result = tcw(["capabilities", "rename", "cli/x", "w"], caps)
    assert result.code == 1, result.err
    assert "2026-10-22-a/capabilities.yaml" in result.err


def test_ac20_a_folder_whose_name_breaks_the_grammar(tcw, caps):
    obj(caps, "capabilities", "cli/has.dot", name="Dot", Status="Supported")
    result = tcw(["capabilities", "rename", "cli/has.dot", "has-dot"], caps)
    assert result.code == 0, result.err
    assert result.out.splitlines() == [
        "demo.capabilities/cli/has.dot -> demo.capabilities/cli/has-dot"]
    assert tcw(["capabilities", "show", "cli/has.dot"], caps).code == 2
    before = snapshot(caps)
    assert tcw(["capabilities", "rename", "cli/x", "has.dot"], caps).code == 2
    assert snapshot(caps) == before


def test_a_move_rewrites_an_upper_case_scheme_link_in_lower_case(tcw, tmp_path):
    """TCW-155 AC 3: a link whose scheme is upper case is rewritten as the
    lower-case one is, and written back in lower case."""
    root = project(tmp_path, "demo", work={})
    obj(root, "capabilities", "cli", name="CLI", Status="Supported")
    obj(root, "capabilities", "cli/x", name="X", Status="Supported",
        parent="demo.capabilities/cli")
    obj(root, "capabilities", "a", name="A", Status="Supported")
    description = root / "docs/capabilities/a/description.md"
    description.write_text("See [a](tcw://demo.capabilities/cli/x) and "
                           "[b](TCW://demo.capabilities/cli/x).\n")
    result = tcw(["capabilities", "rename", "cli/x", "y"], root)
    assert result.code == 0, result.err
    assert description.read_text() == (
        "See [a](tcw://demo.capabilities/cli/y) and "
        "[b](tcw://demo.capabilities/cli/y).\n")
    assert "names demo.capabilities/cli/x, not rewritten" not in result.out + result.err
    assert tcw(["validate"], root).code == 0


# -- AC 21 ---------------------------------------------------------------------------


def test_ac21_other_projects_are_left_and_reported_there(tcw, tmp_path):
    from tests.projectfiles import write_manifest
    core = project(tmp_path, "core", work={})
    app = project(tmp_path, "app", work={})
    obj(core, "capabilities", "cli", name="CLI", Status="Supported")
    obj(core, "capabilities", "cli/x", name="X", Status="Supported")
    obj(app, "capabilities", "a", name="A", Status="Supported")
    write_manifest(app, {"core": "../core"})
    (app / "docs/capabilities/a/description.md").write_text(
        "See [x](tcw://core.capabilities/cli/x).\n")
    before = snapshot(app)
    result = tcw(["capabilities", "rename", "cli/x", "y"], core)
    assert result.code == 0, result.err
    assert result.out.splitlines() == ["core.capabilities/cli/x -> core.capabilities/cli/y"]
    assert snapshot(app) == before
    checked = tcw(["validate"], app)
    assert checked.code == 1
    assert "tcw://core.capabilities/cli/x" in checked.out


# -- AC 25 (the tree half) -------------------------------------------------------------


@pytest.mark.parametrize("argv", [["taxonomy", "rename", "invoice", "bill"],
                                  ["capabilities", "move", "cli/x", "--top"]])
def test_ac25_tree_moves_start_no_process(tcw, taxonomy, monkeypatch, argv):
    import subprocess
    from tests.processes import allowed_read_only_git
    started = []
    real_run, real_popen = subprocess.run, subprocess.Popen

    def run(cmd, *a, **k):
        started.append(list(cmd))
        return real_run(cmd, *a, **k)

    class Popen(real_popen):
        def __init__(self, cmd, *a, **k):
            started.append(list(cmd))
            super().__init__(cmd, *a, **k)
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "Popen", Popen)
    result = tcw(argv, taxonomy)
    assert result.code == 0, result.err
    assert all(allowed_read_only_git(a) for a in started), started


def test_a_path_with_no_own_object_and_no_view_is_not_found(tcw, inherited):
    """Reusing `removal_target` brings TCW-112's rule for `rm` (plan Step 19)."""
    app, core = inherited
    shutil.rmtree(core)
    result = tcw(["capabilities", "rename", "cli/v", "u"], app)
    assert result.code == 4, result.err


# -- every stop ----------------------------------------------------------------------


def test_every_stop_of_a_taxonomy_rename(tcw, tmp_path):
    from tests.move_stops import Fixture, every_stop
    made = []

    def make():
        folder = tmp_path / f"run-{len(made)}"
        folder.mkdir()
        made.append(folder)
        return Fixture(make_taxonomy(folder))
    total = every_stop(pytest.MonkeyPatch.context, make,
                       lambda f: tcw(["taxonomy", "rename", "invoice", "bill"], f.root))
    # refund, pay, cli/x, its description, the capabilities.yaml, the folder.
    assert total == 6


def test_every_stop_of_a_capabilities_move(tcw, tmp_path):
    """Review S1 c: the stops cover a capabilities.yaml rewrite, a Roles value
    keeping its `!`, and an organising folder made inside `roles/`."""
    from tests.move_stops import Fixture, every_stop
    made = []

    def make():
        folder = tmp_path / f"run-{len(made)}"
        folder.mkdir()
        made.append(folder)
        root = project(folder, "demo", work={})
        obj(root, "capabilities", "roles/admin", name="Admin", Status="Supported")
        obj(root, "capabilities", "cli", name="CLI", Status="Supported")
        obj(root, "capabilities", "cli/y", name="Y", Status="Supported",
            Roles=["!demo.capabilities/roles/admin"])
        work = item(root, "2026-10-22-a")
        (work / "capabilities.yaml").write_text("changed: [demo.capabilities/roles/admin]\n")
        return Fixture(root)
    total = every_stop(pytest.MonkeyPatch.context, make,
                       lambda f: tcw(["capabilities", "move", "roles/admin", "--into",
                                      "roles/staff"], f.root))
    # cli/y, the capabilities.yaml, roles/staff/ made, the folder, and the
    # tidy step's try at removing roles/, which still holds staff/.
    assert total == 5


# -- AC 26: every row of the table is rewritten by a rename -------------------------------

from tcw.reference_fields import FIELDS, Field  # noqa: E402

ROWS = [f for f in FIELDS if f.record in ("term", "capability", "capabilities-yaml",
                                          "markdown")]


def _target(row: Field) -> tuple[str, str, str]:
    """The namespace, the old id-path and the new last part a row's case
    renames."""
    if row.namespace == "taxonomy":
        return "taxonomy", "t", "t2"
    if row.group:
        return "capabilities", f"{row.group}/a", "b"
    return "capabilities", "a", "b"


def _hold(root, row: Field, value: str):
    """A record holding `value` at `row`; returns the file."""
    many = [value] if row.many else value
    if row.record == "term":
        return obj(root, "taxonomy", "h", name="H", kind="Vocabulary",
                   **{row.name: many}) / TAXONOMY_STATE
    if row.record == "capability":
        return obj(root, "capabilities", "h", name="H", Status="Supported",
                   **{row.name: many}) / CAPABILITY_STATE
    if row.record == "capabilities-yaml":
        folder = item(root, "2026-10-22-a")
        kind = row.name.split(".")[-1]
        body = {kind: [value]} if "." not in row.name else {"taxonomy": {kind: [value]}}
        (folder / "capabilities.yaml").write_text(yaml.safe_dump(body))
        return folder / "capabilities.yaml"
    folder = obj(root, "capabilities", "h", name="H", Status="Supported")
    (folder / "description.md").write_text(f"See [it](tcw://{value}).\n")
    return folder / "description.md"


@pytest.mark.parametrize("row", ROWS, ids=lambda r: f"{r.record}-{r.name}")
def test_ac26_every_row_is_rewritten(tcw, tmp_path, row):
    root = project(tmp_path, "demo", work={})
    namespace, old, new_last = _target(row)
    if namespace == "taxonomy":
        obj(root, "taxonomy", old, name="T", kind="Vocabulary")
    else:
        obj(root, "capabilities", old, name="A", Status="Supported")
    path = _hold(root, row, f"demo.{namespace}/{old}")
    result = tcw([namespace, "rename", old, new_last], root)
    assert result.code == 0, result.err
    new = f"demo.{namespace}/{old.rpartition('/')[0] + '/' if '/' in old else ''}{new_last}"
    assert new in path.read_text()


def test_ac26_an_added_row_is_rewritten(tcw, tmp_path, monkeypatch):
    import tcw.reference_fields as table
    monkeypatch.setattr(table, "FIELDS", (*table.FIELDS, Field(
        "capability", "Reviewed by", False, "capabilities")))
    root = project(tmp_path, "demo", work={})
    obj(root, "capabilities", "a", name="A", Status="Supported")
    holder = obj(root, "capabilities", "h", name="H", Status="Supported",
                 **{"Reviewed by": "demo.capabilities/a"})
    assert tcw(["capabilities", "rename", "a", "b"], root).code == 0
    assert "Reviewed by: demo.capabilities/b" in (holder / CAPABILITY_STATE).read_text()


def test_into_takes_an_object_address_and_refuses_any_other(tcw, inherited):
    """TCW-110 Design 2.6 and 3.1: `--into` takes an object address as every
    option naming an object does; a folder address is refused as an address
    (exit 2)."""
    app, _ = inherited
    before = snapshot(app)
    result = tcw(["capabilities", "move", "cli/y", "--into", "tcw://app.path/work"], app)
    assert result.code == 2, result.err
    assert "not an id-path" not in result.err, result.err
    assert snapshot(app) == before
    result = tcw(["capabilities", "move", "cli/y", "--into",
                  "tcw://app.capabilities/work"], app)
    assert result.code == 0, result.err
    assert result.out.splitlines() == ["app.capabilities/cli/y -> app.capabilities/work/y"]


@pytest.mark.parametrize("scheme", ["TCW", "Tcw"])
def test_into_reads_an_upper_case_scheme_as_the_address(tcw, inherited, scheme):
    """TCW-155: `--into` reads the scheme in any case, as the lower-case run
    above does."""
    app, _ = inherited
    result = tcw(["capabilities", "move", "cli/y", "--into",
                  f"{scheme}://app.capabilities/work"], app)
    assert result.code == 0, result.err
    assert result.out.splitlines() == ["app.capabilities/cli/y -> app.capabilities/work/y"]
