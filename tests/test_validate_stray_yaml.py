"""A broken YAML file stops only the checks that read it (TCW-130)."""

from __future__ import annotations

import pytest

from tests.objectcli import findings, item, obj, store, tcw  # noqa: F401  (a fixture)
from tests.recordlayout import front_matter_text
from tests.test_inherited_config import made
from tests.test_validate_checks import closing

BROKEN = "a: [1\n"
SKIPPED = "a YAML problem stops it"
NOTE = "taxonomy and capabilities checks skipped"


def misplaced(name: str) -> str:
    return (f"error: docs/taxonomy/till/{name}: is not one of demo.taxonomy/till's files; "
            f"move it into resources/")


@pytest.fixture(params=["state-file", "front-matter"])
def root(request, tmp_path):
    """Two terms, in each of the layouts a record may have."""
    root = made(tmp_path, "demo", **{"record-layout": request.param})
    for name in ("till", "shop"):
        if request.param == "state-file":
            obj(root, "taxonomy", name, name=name.title())
        else:
            folder = store(root, "taxonomy") / name
            folder.mkdir(parents=True)
            (folder / "description.md").write_text(
                front_matter_text({"name": name.title()}, "x\n"), encoding="utf-8")
    assert findings(tcw_validate(root)) == []
    return root


def tcw_validate(root):
    from tests.config.conftest import tcw as run
    return run(root, "validate")


def record(root):
    folder = store(root, "taxonomy") / "shop"
    state = folder / "tcw-taxonomy.yaml"
    return (state, BROKEN) if state.exists() else \
        (folder / "description.md", f"---\n{BROKEN}---\nx\n")


def test_a_stray_file_stops_no_check(root):
    (store(root, "taxonomy") / "till/notes.yaml").write_text(BROKEN)
    ran = tcw_validate(root)
    found = findings(ran)
    assert len(found) == len(set(found)) == 2, ran
    assert found[0].startswith("error: docs/taxonomy/till/notes.yaml: while parsing"), ran
    assert found[1] == misplaced("notes.yaml"), ran
    said = closing(ran)
    assert said["taxonomy"] == "fail (1 error)" and said["capabilities"] == "pass", ran
    assert NOTE not in ran.err, ran


def test_a_broken_record_hides_no_misplaced_file(root):
    path, text = record(root)
    path.write_text(text, encoding="utf-8")
    (store(root, "taxonomy") / "till/notes.yaml").write_text(BROKEN)
    ran = tcw_validate(root)
    found = findings(ran)
    assert len(found) == len(set(found)) == 3 and misplaced("notes.yaml") in found, ran
    said = closing(ran)
    assert said["taxonomy"].startswith("skip") and said["taxonomy"].endswith(SKIPPED), ran
    assert said["capabilities"] == f"skip: {SKIPPED}" and NOTE in ran.err, ran


def test_a_broken_record_alone_is_one_finding(root):
    path, text = record(root)
    path.write_text(text, encoding="utf-8")
    ran = tcw_validate(root)
    assert len(findings(ran)) == 1, ran
    said = closing(ran)
    assert said["taxonomy"] == said["capabilities"] == f"skip: {SKIPPED}", ran


def test_a_stray_file_that_is_valid_is_only_misplaced(root):
    (store(root, "taxonomy") / "till/notes.yaml").write_text("a: 1\n")
    assert findings(tcw_validate(root)) == [misplaced("notes.yaml")]


def test_a_work_items_file_stops_neither_axis(root):
    folder = item(root, "2026-01-01-x")
    (folder / "capabilities.yaml").write_text(BROKEN)
    (store(root, "taxonomy") / "till/notes.yaml").write_text("a: 1\n")
    ran = tcw_validate(root)
    assert misplaced("notes.yaml") in findings(ran), ran
    assert any("capabilities.yaml" in line for line in findings(ran)), ran
    said = closing(ran)
    assert said["capabilities"] == "pass" and said["taxonomy"] == "fail (1 error)", ran


def test_a_state_file_loose_at_the_stores_root_is_no_record(root):
    (store(root, "taxonomy") / "tcw-taxonomy.yaml").write_text(BROKEN)
    ran = tcw_validate(root)
    assert any("the store's root is not an object" in line for line in findings(ran)), ran
    assert NOTE not in ran.err, ran


@pytest.mark.parametrize("axis", ["taxonomy", "capabilities"])
def test_a_yaml_error_no_scan_foresaw_is_a_finding(root, monkeypatch, axis):
    """A file that breaks between the scan and the check, for one."""
    import yaml
    from tcw import validate
    store_class = {"taxonomy": validate.FsTaxonomyStore,
                   "capabilities": validate.FsCapabilitiesStore}[axis]

    def fails(self, *args, **kwargs):
        raise yaml.YAMLError("broke in between")
    monkeypatch.setattr(store_class, "check", fails)
    [found] = validate._run_check(root, axis)
    assert found.severity == "error" and "broke in between" in found.message, found


@pytest.mark.parametrize("held", [b'name: "x\x01"\n', b"name: x\xff\n"],
                         ids=["forbidden character", "not UTF-8"])
def test_a_record_that_cannot_be_read_as_text_is_one_finding(root, held):
    path, text = record(root)
    path.write_bytes(held if path.suffix == ".yaml" else b"---\n" + held + b"---\nx\n")
    ran = tcw_validate(root)
    [found] = findings(ran)
    assert found.startswith(f"error: docs/taxonomy/shop/{path.name}: "), ran
    assert closing(ran)["taxonomy"] == f"skip: {SKIPPED}", ran
