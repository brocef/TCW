"""`tcw project convert-records` (TCW-183 Design 5, 6.1; AC 11, 12, 13, 14,
15, 16 and 19): converting a project's own terms and capabilities between
the two layouts, safely when interrupted, and the setting written last."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

from tcw.project_files import VERSION_KEY
from tests.recordlayout import (DESCRIPTION, front_matter_text, layout_project,
                                running_ahead)  # noqa: F401  (fixture)
from tests.statefiles import CAPABILITY_STATE, TAXONOMY_STATE
from tests.test_tree_inheritance import findings, home, inherits, record, tcw  # noqa: F401

CONFIG = ".tcw/tcw-config.yaml"
CONVERT = ("project", "convert-records")


def _files(root: Path) -> dict[str, bytes]:
    """Every file below `root` but git's, by its path relative to `root`."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(root).parts}


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def _uc4_project(tmp_path: Path, version: str) -> tuple[Path, Path]:
    """AC 11's project: `app`, whose stores sit in `stores`, a repository of
    their own (UC-4), holding a term and a capability, an override of an
    inherited term, a record with no `description.md`, a state file with a
    comment, one with a hand-quoted version, and one with no final newline.
    Returns `(app, stores)`."""
    stores = tmp_path / "stores"
    stores.mkdir()
    subprocess.run(["git", "init", "-q", str(stores)], check=True)
    core = layout_project(tmp_path, "core", layout="state-file")
    _write(core / "docs/taxonomy/ledger" / TAXONOMY_STATE,
           f"tcw-version: {version}\nname: Ledger\nkind: Vocabulary\n")
    _write(core / "docs/taxonomy/ledger" / DESCRIPTION, "The book.\n")
    app = layout_project(tmp_path, "app", layout=None,
                         config="taxonomy:\n  path: ../stores/taxonomy\n"
                                "capabilities:\n  path: ../stores/capabilities\n")
    inherits(app, core)
    tax, caps = stores / "taxonomy", stores / "capabilities"
    _write(tax / "invoice" / TAXONOMY_STATE,
           f"tcw-version: {version}\n# Kept by billing.\nname: Invoice\nkind: Vocabulary\n")
    _write(tax / "invoice" / DESCRIPTION, "An invoice.\r\n\r\nWindows endings")
    _write(tax / "paid" / TAXONOMY_STATE,
           f"tcw-version: '{version}'\nname: Paid\nkind: Vocabulary\n")
    _write(tax / "ledger" / TAXONOMY_STATE, f"tcw-version: {version}\nname: Books\n")
    _write(caps / "billing" / "charge" / CAPABILITY_STATE,
           f"tcw-version: {version}\nname: Charge\nStatus: Missing")       # no newline
    _write(caps / "billing" / "charge" / DESCRIPTION, "Charges.\n")
    _write(caps / "billing" / "charge" / "resources" / "note.md", "A note.\n")
    return app, stores


def _shown(tcw, app: Path) -> dict:
    out = {}
    for ident in ("invoice", "paid", "ledger"):
        term = record(tcw(app, "taxonomy", "show", ident, "--json"), "term")
        out[ident] = {k: term[k] for k in ("name", "kind", "description", "owner")}
    cap = record(tcw(app, "capabilities", "show", "billing/charge", "--json"), "capability")
    out["charge"] = {k: cap[k] for k in ("name", "status", "body", "fields")}
    return out


# -- AC 11: there and back --------------------------------------------------------------


def test_ac11_to_front_matter_and_back(tmp_path, tcw, running_ahead):
    app, stores = _uc4_project(tmp_path, "4.0.0")
    before_files = _files(stores)
    before_config = (app / CONFIG).read_bytes()
    before = _shown(tcw, app)

    ran = tcw(app, *CONVERT, "--to", "front-matter")
    assert ran.code == 0, ran
    assert ran.out == ""
    after = _files(stores)
    assert not [p for p in after if p.endswith((TAXONOMY_STATE, CAPABILITY_STATE))]
    assert _shown(tcw, app) == before
    invoice = after["taxonomy/invoice/description.md"].decode()
    assert invoice == ("---\ntcw-version: 4.0.0\n# Kept by billing.\nname: Invoice\n"
                       "kind: Vocabulary\n---\n\nAn invoice.\r\n\r\nWindows endings")
    assert after["taxonomy/paid/description.md"].decode().startswith(
        "---\ntcw-version: '4.0.0'\n")
    assert after["taxonomy/ledger/description.md"].decode() == \
        "---\ntcw-version: 4.0.0\nname: Books\n---\n"
    assert after["capabilities/billing/charge/description.md"].decode() == \
        "---\ntcw-version: 4.0.0\nname: Charge\nStatus: Missing\n---\n\nCharges.\n"
    assert after["capabilities/billing/charge/resources/note.md"] == b"A note.\n"
    # Every file written and removed is named, by its path.
    lines = ran.err.splitlines()
    for rel in ("taxonomy/invoice", "taxonomy/paid", "taxonomy/ledger",
                "capabilities/billing/charge"):
        state = TAXONOMY_STATE if rel.startswith("taxonomy") else CAPABILITY_STATE
        assert any(l.startswith("wrote ") and l.endswith(f"stores/{rel}/description.md")
                   for l in lines), ran.err
        assert any(l.startswith("removed ") and l.endswith(f"stores/{rel}/{state}")
                   for l in lines), ran.err
    assert lines[-1] == "converted 4 records to front-matter", ran.err
    config = yaml.safe_load((app / CONFIG).read_text())
    assert config["record-layout"] == "front-matter"
    assert config[VERSION_KEY] == running_ahead
    assert tcw(app, "validate").code == 0

    back = tcw(app, *CONVERT, "--to", "state-file")
    assert back.code == 0, back
    restored = _files(stores)
    expected = dict(before_files)
    # The two records that had no description.md now declare an empty one.
    expected["taxonomy/ledger/description.md"] = b""
    expected["taxonomy/paid/description.md"] = b""
    expected["capabilities/billing/charge/tcw-capability.yaml"] += b"\n"  # final newline
    assert restored == expected
    config = yaml.safe_load((app / CONFIG).read_text())
    assert config["record-layout"] == "state-file"
    assert config[VERSION_KEY] == running_ahead          # never stamped back down
    assert (app / CONFIG).read_bytes() != before_config
    assert _shown(tcw, app) == before


# -- AC 12: dry run, then nothing to do ---------------------------------------------------


def test_ac12_dry_run_writes_nothing_and_says_would(tmp_path, tcw, running_ahead):
    app, stores = _uc4_project(tmp_path, "4.0.0")
    before, config = _files(stores), (app / CONFIG).read_bytes()
    ran = tcw(app, *CONVERT, "--to", "front-matter", "--dry-run")
    assert ran.code == 0, ran
    assert _files(stores) == before and (app / CONFIG).read_bytes() == config
    lines = ran.err.splitlines()
    assert lines and all(l.startswith("would ") for l in lines), ran.err
    assert any(l.startswith("would wrote ") or l.startswith("would write ") for l in lines)
    assert lines[-1] == "would convert 4 records to front-matter", ran.err


def test_ac12_a_second_run_has_nothing_to_convert(tmp_path, tcw, running_ahead):
    app, stores = _uc4_project(tmp_path, "4.0.0")
    assert tcw(app, *CONVERT, "--to", "front-matter").code == 0
    before = _files(tmp_path)
    again = tcw(app, *CONVERT, "--to", "front-matter")
    assert again.code == 0, again
    assert again.err.strip() == "nothing to convert; records are already front-matter"
    assert _files(tmp_path) == before
    plain = tcw(app, *CONVERT)
    assert plain.code == 0 and "nothing to convert" in plain.err, plain


# -- AC 13: stopped part-way, then finished -------------------------------------------------


def test_ac13_a_run_stopped_by_a_failed_write_is_finished_by_the_next(
        tmp_path, tcw, running_ahead, monkeypatch):
    app, stores = _uc4_project(tmp_path, "4.0.0")
    config = (app / CONFIG).read_bytes()
    before = _shown(tcw, app)
    from tcw.store import fs
    real = fs._atomic_write_all
    calls = {"n": 0}

    def fail_on_third(pairs):
        calls["n"] += 1
        if calls["n"] == 3:
            raise OSError(28, "No space left on device")
        return real(pairs)
    monkeypatch.setattr(fs, "_atomic_write_all", fail_on_third)
    ran = tcw(app, *CONVERT, "--to", "front-matter")
    assert ran.code == 1, ran
    assert "run the same command again" in ran.err, ran
    assert (app / CONFIG).read_bytes() == config               # the setting is unchanged
    monkeypatch.setattr(fs, "_atomic_write_all", real)
    # Some records are converted, the rest are not, and none is lost: the
    # state-file project now reports each converted one as in the other layout.
    listed = tcw(app, "taxonomy", "list")
    assert listed.code == 1 and "front-matter layout" in listed.err, listed
    finished = tcw(app, *CONVERT, "--to", "front-matter")
    assert finished.code == 0, finished
    assert not [p for p in _files(stores) if p.endswith((TAXONOMY_STATE, CAPABILITY_STATE))]
    assert yaml.safe_load((app / CONFIG).read_text())["record-layout"] == "front-matter"
    assert tcw(app, "taxonomy", "list").code == 0
    # No record was lost on the way.
    assert _shown(tcw, app) == before


def test_ac13_a_half_converted_folder_with_equal_mappings_is_finished(
        tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout=None)
    folder = app / "docs/taxonomy/invoice"
    _write(folder / TAXONOMY_STATE, f"tcw-version: {running_ahead}\nname: Invoice\n")
    _write(folder / DESCRIPTION, f"---\ntcw-version: {running_ahead}\nname: Invoice\n"
                                 f"---\n\nBody.\n")
    listed = tcw(app, "taxonomy", "list")
    assert listed.code == 1 and "half converted" in listed.err, listed
    ran = tcw(app, *CONVERT, "--to", "front-matter")
    assert ran.code == 0, ran
    assert sorted(p.name for p in folder.iterdir()) == [DESCRIPTION]
    assert (folder / DESCRIPTION).read_text().endswith("---\n\nBody.\n")


def test_ac13_finishing_towards_state_file_keeps_the_state_file(tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout=None)
    folder = app / "docs/taxonomy/invoice"
    _write(folder / TAXONOMY_STATE, f"tcw-version: {running_ahead}\nname: Invoice\n")
    _write(folder / DESCRIPTION, f"---\ntcw-version: {running_ahead}\nname: Invoice\n"
                                 f"---\n\nBody.\n")
    ran = tcw(app, *CONVERT)
    assert ran.code == 0, ran
    assert (folder / DESCRIPTION).read_text() == "Body.\n"
    assert (folder / TAXONOMY_STATE).read_text() == \
        f"tcw-version: {running_ahead}\nname: Invoice\n"


def test_ac13_a_half_converted_folder_whose_mappings_differ_is_refused(
        tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout=None)
    folder = app / "docs/taxonomy/invoice"
    _write(folder / TAXONOMY_STATE, f"tcw-version: {running_ahead}\nname: Invoice\n")
    _write(folder / DESCRIPTION, f"---\ntcw-version: {running_ahead}\nname: Bill\n---\n")
    before = _files(app)
    ran = tcw(app, *CONVERT, "--to", "front-matter")
    assert ran.code == 1, ran
    assert f"docs/taxonomy/invoice/{TAXONOMY_STATE}" in ran.err
    assert "docs/taxonomy/invoice/description.md" in ran.err
    assert _files(app) == before


# -- AC 14: an older TCW refuses the converted project ------------------------------------


def test_ac14_the_shared_version_is_stamped_so_an_older_tcw_refuses(
        tmp_path, tcw, running_ahead, monkeypatch):
    app = layout_project(tmp_path, "app", layout=None)
    (app / CONFIG).write_text("tcw-version: 4.0.0\nid: app\n")
    _write(app / "docs/taxonomy/invoice" / TAXONOMY_STATE,
           "tcw-version: 4.0.0\nname: Invoice\nkind: Vocabulary\n")
    assert tcw(app, *CONVERT, "--to", "front-matter").code == 0
    assert yaml.safe_load((app / CONFIG).read_text())[VERSION_KEY] == running_ahead
    monkeypatch.setattr("tcw.project_files.__version__", "4.2.0")
    older = tcw(app, "taxonomy", "list")
    assert older.code == 1, older
    assert "newer than this TCW (4.2.0); upgrade TCW" in older.err
    assert older.out == ""


# -- AC 15: a hand-set setting, finished by a run with no --to ----------------------------


def test_ac15_a_run_with_no_to_restamps_a_hand_set_setting(tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout=None)
    (app / CONFIG).write_text("tcw-version: 4.0.0\nid: app\nrecord-layout: front-matter\n")
    assert tcw(app, "validate").code == 1
    ran = tcw(app, *CONVERT)
    assert ran.code == 0, ran
    assert yaml.safe_load((app / CONFIG).read_text())[VERSION_KEY] == running_ahead
    assert tcw(app, "validate").code == 0


def test_an_empty_project_converted_only_gets_the_setting(tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout=None)
    ran = tcw(app, *CONVERT, "--to", "front-matter")
    assert ran.code == 0, ran
    config = (app / CONFIG).read_text()
    assert "record-layout: front-matter" in config
    assert ran.err.splitlines()[-1] == "converted 0 records to front-matter"


# -- AC 16: the family is not touched -----------------------------------------------------


def test_ac16_a_parents_and_a_childs_files_are_never_changed(tmp_path, tcw, running_ahead):
    core = layout_project(tmp_path, "core", layout="state-file")
    _write(core / "docs/taxonomy/ledger" / TAXONOMY_STATE,
           f"tcw-version: {running_ahead}\nname: Ledger\nkind: Vocabulary\n")
    app = layout_project(tmp_path, "app", layout=None)
    kid = layout_project(tmp_path, "kid", layout=None)
    inherits(app, core)
    inherits(kid, app)
    _write(app / "docs/taxonomy/invoice" / TAXONOMY_STATE,
           f"tcw-version: {running_ahead}\nname: Invoice\nkind: Vocabulary\n")
    _write(kid / "docs/taxonomy/paid" / TAXONOMY_STATE,
           f"tcw-version: {running_ahead}\nname: Paid\nkind: Vocabulary\n")
    before = {p: _files(p) for p in (core, kid)}
    assert tcw(app, *CONVERT, "--to", "front-matter").code == 0
    assert {p: _files(p) for p in (core, kid)} == before
    # Each still reads the family across the two layouts.
    assert tcw(kid, "taxonomy", "list", "--scope", "up").code == 0


# -- AC 19: refused before anything is written ---------------------------------------------


def _refused(tcw, app: Path, *names: str):
    before = _files(app)
    ran = tcw(app, *CONVERT, "--to", "front-matter")
    assert ran.code == 1, ran
    for name in names:
        assert name in ran.err, ran
    assert _files(app) == before
    return ran


def test_ac19_an_organising_folder_holding_a_description_is_refused(
        tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout=None)
    _write(app / "docs/capabilities/billing/charge" / CAPABILITY_STATE,
           f"tcw-version: {running_ahead}\nname: Charge\nStatus: Missing\n")
    _write(app / "docs/capabilities/billing" / DESCRIPTION, "About billing.\n")
    _refused(tcw, app, "docs/capabilities/billing/description.md")


def test_ac19_the_stores_root_holding_a_description_is_refused(tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout=None)
    _write(app / "docs/taxonomy" / DESCRIPTION, "About the taxonomy.\n")
    _refused(tcw, app, "docs/taxonomy/description.md")


@pytest.mark.parametrize("marker", ["---", "..."])
def test_ac19_a_state_file_holding_a_document_marker_is_refused(
        tmp_path, tcw, running_ahead, marker):
    app = layout_project(tmp_path, "app", layout=None)
    _write(app / "docs/taxonomy/invoice" / TAXONOMY_STATE,
           f"tcw-version: {running_ahead}\nname: Invoice\nkind: Vocabulary\n{marker}\n")
    _refused(tcw, app, f"docs/taxonomy/invoice/{TAXONOMY_STATE}", marker)


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root writes a read-only file")
def test_ac19_a_read_only_shared_file_is_refused(tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout=None)
    _write(app / "docs/taxonomy/invoice" / TAXONOMY_STATE,
           f"tcw-version: {running_ahead}\nname: Invoice\nkind: Vocabulary\n")
    (app / CONFIG).chmod(0o444)
    try:
        _refused(tcw, app, CONFIG)
    finally:
        (app / CONFIG).chmod(0o644)


def test_an_unreadable_record_is_refused(tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout=None)
    _write(app / "docs/taxonomy/invoice" / TAXONOMY_STATE,
           "tcw-version: 99.0.0\nname: Invoice\n")
    _write(app / "docs/taxonomy/paid" / TAXONOMY_STATE, "tcw-version: 4.0.0\nname: [\n")
    ran = _refused(tcw, app, f"docs/taxonomy/invoice/{TAXONOMY_STATE}",
                   f"docs/taxonomy/paid/{TAXONOMY_STATE}")
    assert "newer than this TCW" in ran.err


# -- Review round 1, F2: a folder's own description is not a record -----------------------


def _grouped(tmp_path: Path, version: str) -> Path:
    """A state-file project whose organising folder `group` has a
    `description.md` with front matter that is no record's."""
    app = layout_project(tmp_path, "app", layout=None)
    _write(app / "docs/taxonomy/group" / DESCRIPTION, "---\ntitle: Notes\n---\n\nAbout.\n")
    _write(app / "docs/taxonomy/group/inner" / TAXONOMY_STATE,
           f"tcw-version: {version}\nname: Inner\nkind: Vocabulary\n")
    return app


@pytest.mark.parametrize("argv", [(), ("--to", "state-file")])
def test_an_organising_folders_description_is_not_converted_to_state_file(
        tmp_path, tcw, running_ahead, argv):
    app = _grouped(tmp_path, running_ahead)
    assert tcw(app, "taxonomy", "list").code == 0
    before = _files(app)
    ran = tcw(app, *CONVERT, *argv)
    assert ran.code == 0, ran
    assert "refused" not in ran.err and "tcw-version" not in ran.err, ran
    assert ran.err.strip() == "nothing to convert; records are already state-file"
    assert _files(app) == before


def test_an_organising_folders_description_is_refused_as_not_a_record(
        tmp_path, tcw, running_ahead):
    app = _grouped(tmp_path, running_ahead)
    ran = _refused(tcw, app, "docs/taxonomy/group/description.md")
    assert "this folder is not a record" in ran.err, ran
    assert "tcw-version" not in ran.err, ran


def test_a_refusal_names_front_matters_error_at_the_files_line(tmp_path, tcw, running_ahead):
    """Review round 2, N1: the conversion reports a YAML error in front
    matter as every other reader does, at the file and the file's line."""
    app = layout_project(tmp_path, "app", layout="front-matter")
    _write(app / "docs/taxonomy/bad" / DESCRIPTION,
           f"---\ntcw-version: {running_ahead}\nname: 'unclosed\n---\n\nBody.\n")
    before = _files(app)
    ran = tcw(app, *CONVERT, "--to", "state-file")
    assert ran.code == 1, ran
    assert "docs/taxonomy/bad/description.md" in ran.err, ran
    assert "line 3, column 7" in ran.err and "line 2, column 7" not in ran.err, ran
    assert "<unicode string>" not in ran.err, ran
    assert _files(app) == before


def test_a_front_matter_project_never_calls_a_record_not_a_record(tmp_path, tcw, running_ahead):
    """Under front-matter every `description.md` makes its folder a record,
    so Design 5.3's "not a record" refusal, which is for a state-file
    project about to convert, never applies; a record already in the target
    layout whose YAML is broken is left alone (review round 1, F5)."""
    app = layout_project(tmp_path, "app", layout="front-matter")
    _write(app / "docs/taxonomy/bad" / DESCRIPTION,
           f"---\ntcw-version: {running_ahead}\nname: 'unclosed\n---\n\nBody.\n")
    ran = tcw(app, *CONVERT, "--to", "front-matter")
    assert "not a record" not in ran.err, ran
    assert ran.code == 0 and "nothing to convert" in ran.err, ran


def test_one_record_is_counted_as_one(tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout=None)
    _write(app / "docs/taxonomy/invoice" / TAXONOMY_STATE,
           f"tcw-version: {running_ahead}\nname: Invoice\nkind: Vocabulary\n")
    dry = tcw(app, *CONVERT, "--to", "front-matter", "--dry-run")
    assert dry.err.splitlines()[-1] == "would convert 1 record to front-matter", dry
    ran = tcw(app, *CONVERT, "--to", "front-matter")
    assert ran.err.splitlines()[-1] == "converted 1 record to front-matter", ran


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root writes into a read-only folder")
@pytest.mark.skipif(os.name == "nt", reason="a folder's mode does not stop a write inside it on Windows")
def test_a_stopped_run_names_the_record_file_and_the_reason(tmp_path, tcw, running_ahead):
    """QA scenario 7: the file that could not be written, not the temporary
    file beside it, and no Python error number."""
    app = layout_project(tmp_path, "app", layout=None)
    folder = app / "docs/taxonomy/invoice"
    _write(folder / TAXONOMY_STATE,
           f"tcw-version: {running_ahead}\nname: Invoice\nkind: Vocabulary\n")
    folder.chmod(0o555)
    try:
        ran = tcw(app, *CONVERT, "--to", "front-matter")
    finally:
        folder.chmod(0o755)
    assert ran.code == 1, ran
    assert "stopped at docs/taxonomy/invoice/description.md: Permission denied" in ran.err, ran
    assert "Errno" not in ran.err and ".tmp" not in ran.err, ran
    assert "run the same command again" in ran.err, ran


# -- The last review before release ------------------------------------------------------


def _one_term(tmp_path: Path, version: str) -> tuple[Path, Path]:
    app = layout_project(tmp_path, "app", layout=None)
    folder = app / "docs/taxonomy/invoice"
    _write(folder / TAXONOMY_STATE, f"tcw-version: {version}\nname: Invoice\nkind: Vocabulary\n")
    _write(folder / DESCRIPTION, "A bill.\n")
    return app, folder


@pytest.mark.parametrize("name", [TAXONOMY_STATE, DESCRIPTION, CONFIG])
def test_an_edit_made_while_converting_is_never_lost(tmp_path, running_ahead, name):
    """Finding 3: what is written was worked out from the texts read at the
    start, so a file changed since stops the run before it is replaced."""
    from tcw import convert_records
    from tcw.errors import BackendError
    app, folder = _one_term(tmp_path, running_ahead)
    plan = convert_records.plan(app, "front-matter")
    file = app / CONFIG if name == CONFIG else folder / name
    edited = file.read_text() + "# Edited meanwhile.\n"
    file.write_text(edited)
    with pytest.raises(BackendError, match="changed while"):
        convert_records.apply(plan, lambda *_: None)
    assert file.read_text() == edited
    assert "record-layout" not in (app / CONFIG).read_text()


def test_a_misspelled_description_is_refused(tmp_path, tcw, running_ahead):
    """Finding 4: on a disk that ignores letter case, the fields would go into
    `Description.md`, which is no record on a disk that does not."""
    app, folder = _one_term(tmp_path, running_ahead)
    (folder / DESCRIPTION).rename(folder / "Description.md")
    ran = _refused(tcw, app, "docs/taxonomy/invoice/Description.md")
    assert "rename it to description.md" in ran.err, ran


def test_a_description_nested_in_a_misplaced_folder_is_refused(tmp_path, tcw, running_ahead):
    """Finding 5: every folder that would become a record, however deep."""
    app, folder = _one_term(tmp_path, running_ahead)
    _write(folder / "stuff/deep" / DESCRIPTION, "Notes.\n")
    ran = _refused(tcw, app, "docs/taxonomy/invoice/stuff/deep/description.md")
    assert "this folder is not a record" in ran.err, ran


@pytest.mark.parametrize("name", [TAXONOMY_STATE, DESCRIPTION])
def test_a_record_file_that_is_a_symbolic_link_is_refused(tmp_path, tcw, running_ahead, name):
    """Finding 7: converting would replace the link, and copy in text TCW
    refuses to read when the link leaves the store."""
    app, folder = _one_term(tmp_path, running_ahead)
    outside = tmp_path / "outside.txt"
    (folder / name).rename(outside)
    (folder / name).symlink_to(outside)
    ran = _refused(tcw, app, f"docs/taxonomy/invoice/{name}")
    assert "symbolic link" in ran.err, ran
    assert (folder / name).is_symlink()


@pytest.mark.skipif(os.name != "nt", reason="the read-only attribute stops a delete only on Windows")
def test_convert_removes_a_read_only_state_file(tmp_path, tcw, running_ahead):
    """TCW-236: the state file the conversion replaces is deleted on Windows
    too when it is read-only, as on macOS and Linux."""
    import stat
    app, folder = _one_term(tmp_path, running_ahead)
    os.chmod(folder / TAXONOMY_STATE, stat.S_IREAD)
    ran = tcw(app, *CONVERT, "--to", "front-matter")
    assert ran.code == 0, ran
    assert not (folder / TAXONOMY_STATE).exists()
    assert (folder / DESCRIPTION).read_text().startswith("---\n")
