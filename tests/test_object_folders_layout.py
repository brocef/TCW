"""Which folders are records under each `record-layout` (TCW-183 Design 3;
AC 8, AC 18 and the classification half of AC 7), tested on
`tcw.object_folders` directly: the walk, `is_object`, `read_record`, the
removal guard and the shape findings."""

from __future__ import annotations

from pathlib import Path

import pytest

from tcw import object_folders as of
from tests.recordlayout import DESCRIPTION, front_matter_text, write_record
from tests.statefiles import TAXONOMY_STATE, write_state_data

NS = "taxonomy"
CONVERT = "run 'tcw project convert-records'"


def _store(tmp_path: Path) -> Path:
    root = tmp_path / "docs" / "taxonomy"
    root.mkdir(parents=True)
    return root


def _fm(root: Path, path: str, body: str = "", **fields) -> Path:
    folder = root / path
    folder.mkdir(parents=True, exist_ok=True)
    (folder / DESCRIPTION).write_text(front_matter_text({"name": "N", **fields}, body))
    return folder


def _sf(root: Path, path: str, **fields) -> Path:
    folder = root / path
    write_state_data(folder / TAXONOMY_STATE, {"name": "N", **fields})
    return folder


# -- Design 3.1: the marker follows the setting --------------------------------------


def test_under_front_matter_description_md_marks_an_object(tmp_path):
    root = _store(tmp_path)
    _fm(root, "a")
    _fm(root, "group/b")
    (root / "a" / "c").mkdir()
    (root / "a" / "c" / DESCRIPTION).write_text("no front matter, still the marker\n")
    found = of.walk(root, NS, layout=of.FRONT_MATTER)
    assert found.objects == ("a", "a/c", "group/b")
    assert ("group", of.ORGANISING, "") in found.folders
    for path in ("a", "a/c", "group/b"):
        assert of.is_object(root, NS, path, layout=of.FRONT_MATTER)
    assert not of.is_object(root, NS, "group", layout=of.FRONT_MATTER)


def test_under_state_file_a_plain_description_md_marks_nothing(tmp_path):
    """Today's rule: a folder with a `description.md` and no state file is
    not an object, unless that file is a front-matter record (3.2)."""
    root = _store(tmp_path)
    (root / "group").mkdir()
    (root / "group" / DESCRIPTION).write_text("Just words.\n")
    _sf(root, "group/b")
    found = of.walk(root, NS, layout=of.STATE_FILE)
    assert found.objects == ("group/b",)
    assert not of.is_object(root, NS, "group", layout=of.STATE_FILE)


def test_the_layout_defaults_to_state_file(tmp_path):
    root = _store(tmp_path)
    _fm(root, "a")
    _sf(root, "b")
    assert of.walk(root, NS) == of.walk(root, NS, layout=of.STATE_FILE)
    assert of.is_object(root, NS, "a") == of.is_object(root, NS, "a", layout=of.STATE_FILE)


# -- AC 18: organising, misplaced and the root under front-matter -----------------------


def test_ac18_a_folder_holding_objects_and_no_description_is_organising(tmp_path):
    root = _store(tmp_path)
    _fm(root, "cli/x")
    found = of.walk(root, NS, layout=of.FRONT_MATTER)
    assert found.objects == ("cli/x",)
    assert ("cli", of.ORGANISING, "") in found.folders
    assert of.folder_parent(root, NS, "cli/x", layout=of.FRONT_MATTER) is None


def test_ac18_a_folder_inside_an_object_with_no_description_is_misplaced(tmp_path):
    root = _store(tmp_path)
    _fm(root, "a")
    (root / "a" / "stray").mkdir()
    (root / "a" / "stray" / "notes.txt").write_text("x")
    found = of.walk(root, NS, layout=of.FRONT_MATTER)
    assert ("a/stray", of.MISPLACED, "a") in found.folders
    problems = of.shape_problems(found, root, NS, "app", layout=of.FRONT_MATTER)
    messages = [p.message for p in problems if p.where.endswith("a/stray")]
    assert messages and "it has no description.md" in messages[0], messages
    assert TAXONOMY_STATE not in messages[0]


def test_ac18_the_misplaced_message_names_the_state_file_under_state_file(tmp_path):
    root = _store(tmp_path)
    _sf(root, "a")
    (root / "a" / "stray").mkdir()
    (root / "a" / "stray" / "notes.txt").write_text("x")
    found = of.walk(root, NS, layout=of.STATE_FILE)
    problems = of.shape_problems(found, root, NS, "app", layout=of.STATE_FILE)
    messages = [p.message for p in problems if p.where.endswith("a/stray")]
    assert f"it has no {TAXONOMY_STATE}" in messages[0], messages


def test_ac18_a_description_md_in_the_root_is_reported_as_a_root_state_file(tmp_path):
    root = _store(tmp_path)
    (root / DESCRIPTION).write_text(front_matter_text({"name": "Root"}, ""))
    _fm(root, "a")
    found = of.walk(root, NS, layout=of.FRONT_MATTER)
    assert (DESCRIPTION, of.ROOT_STATE, "") in found.files
    problems = of.shape_problems(found, root, NS, "app", layout=of.FRONT_MATTER)
    assert any(p.where.endswith(DESCRIPTION) and "the store's root is not an object"
               in p.message and p.severity == "error" for p in problems), problems


def test_ac18_a_root_description_md_under_state_file_is_only_a_loose_file(tmp_path):
    root = _store(tmp_path)
    (root / DESCRIPTION).write_text("About this store.\n")
    found = of.walk(root, NS, layout=of.STATE_FILE)
    assert (DESCRIPTION, of.LOOSE, "") in found.files


def test_ac18_the_length_finding_is_at_the_marker(tmp_path):
    root = _store(tmp_path)
    long = "/".join(["a" * 100, "b" * 100, "c" * 100])
    _fm(root, long)
    problems = of.length_problems([long], root, NS, "app", layout=of.FRONT_MATTER)
    assert problems and problems[0].where.endswith(f"{long}/{DESCRIPTION}")


# -- Design 3.2: a record in the other layout, and a half-converted one ------------------


def _assert_unreadable(folder: Path, layout: str, file: Path, words: str):
    data, problem, where = of.read_record(folder, NS, layout=layout)
    assert data is None, data
    assert problem is not None and words in problem and CONVERT in problem, problem
    assert where == file


def test_ac7_a_state_file_record_under_front_matter_is_an_object_in_the_other_layout(
        tmp_path):
    root = _store(tmp_path)
    folder = _sf(root, "a")
    _fm(root, "a/inner")
    assert of.walk(root, NS, layout=of.FRONT_MATTER).objects == ("a", "a/inner")
    _assert_unreadable(folder, of.FRONT_MATTER, folder / TAXONOMY_STATE,
                       "this record is in the state-file layout, but the project's "
                       "record-layout is front-matter")


def test_ac7_a_front_matter_record_under_state_file_is_an_object_in_the_other_layout(
        tmp_path):
    root = _store(tmp_path)
    folder = _fm(root, "a")
    _sf(root, "a/inner")
    assert of.walk(root, NS, layout=of.STATE_FILE).objects == ("a", "a/inner")
    assert of.is_object(root, NS, "a", layout=of.STATE_FILE)
    _assert_unreadable(folder, of.STATE_FILE, folder / DESCRIPTION,
                       "this record is in the front-matter layout, but the project's "
                       "record-layout is state-file")


@pytest.mark.parametrize("layout", [of.STATE_FILE, of.FRONT_MATTER])
def test_ac7_a_folder_holding_both_is_half_converted_under_either_layout(tmp_path, layout):
    root = _store(tmp_path)
    folder = _sf(root, "a")
    (folder / DESCRIPTION).write_text(front_matter_text({"name": "N"}, "Body\n"))
    _sf(root, "a/inner")
    assert of.walk(root, NS, layout=layout).objects == ("a", "a/inner")
    _assert_unreadable(folder, layout, folder,
                       "this record is half converted between layouts")


def test_a_state_file_beside_a_plain_description_is_not_half_converted(tmp_path):
    root = _store(tmp_path)
    folder = _sf(root, "a", kind="Vocabulary")
    (folder / DESCRIPTION).write_text("---\nnot: a record, no version\n---\n")
    data, problem, where = of.read_record(folder, NS, layout=of.STATE_FILE)
    assert problem is None and data == {"name": "N", "kind": "Vocabulary"}
    assert where == folder / TAXONOMY_STATE


# -- reading a front-matter record ----------------------------------------------------


def test_read_record_reads_the_front_matter_without_its_version(tmp_path):
    root = _store(tmp_path)
    folder = _fm(root, "a", "Body\n", kind="Vocabulary")
    data, problem, where = of.read_record(folder, NS, layout=of.FRONT_MATTER)
    assert problem is None
    assert data == {"name": "N", "kind": "Vocabulary"}
    assert where == folder / DESCRIPTION


@pytest.mark.parametrize("text,words", [
    ("Just a description.\n", "has no front matter: its first line must be '---'"),
    ("---\nname: A\n", "its front matter is not closed"),
])
def test_design_3_3_no_front_matter_is_a_version_problem(tmp_path, text, words):
    root = _store(tmp_path)
    folder = root / "a"
    folder.mkdir()
    (folder / DESCRIPTION).write_text(text)
    data, problem, where = of.read_record(folder, NS, layout=of.FRONT_MATTER)
    assert data is None and where == folder / DESCRIPTION
    assert problem.startswith(words), problem


def test_design_2_4_a_newer_version_in_front_matter_is_the_version_problem(tmp_path):
    root = _store(tmp_path)
    folder = root / "a"
    folder.mkdir()
    (folder / DESCRIPTION).write_text("---\ntcw-version: 99.0.0\nname: A\n---\n")
    data, problem, _ = of.read_record(folder, NS, layout=of.FRONT_MATTER)
    assert data is None and "newer than this TCW" in problem


def test_front_matter_that_does_not_parse_raises_as_a_state_file_does(tmp_path):
    import yaml
    root = _store(tmp_path)
    folder = root / "a"
    folder.mkdir()
    (folder / DESCRIPTION).write_text("---\ntcw-version: 4.3.0\nname: [\n---\n")
    with pytest.raises(yaml.YAMLError):
        of.read_record(folder, NS, layout=of.FRONT_MATTER)


def test_an_absent_record_reads_as_an_empty_mapping(tmp_path):
    root = _store(tmp_path)
    (root / "a").mkdir()
    for layout in of.LAYOUTS:
        assert of.read_record(root / "a", NS, layout=layout)[:2] == ({}, None)


# -- AC 8 / Design 3.4: the removal guard sees a front-matter child -------------------


def test_ac8_removal_blockers_counts_a_front_matter_child(tmp_path):
    root = _store(tmp_path)
    folder = _fm(root, "a")
    _fm(root, "a/inner")
    (root / "a" / "resources").mkdir()
    (root / "a" / "resources" / DESCRIPTION).write_text("An attachment, no record.\n")
    assert of.removal_blockers(folder, root) == [("a/inner", "state")]


def test_ac8_the_folders_own_description_is_not_a_blocker(tmp_path):
    root = _store(tmp_path)
    folder = _fm(root, "a")
    assert of.removal_blockers(folder, root) == []
