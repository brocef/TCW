import os
import subprocess
from pathlib import Path

import pytest
import yaml

from tcw.store.fs import FsCapabilitiesStore, FsTaxonomyStore, init
from tcw.findings import Finding
from tcw.validate import ValidationTarget, validate
from tests.projectfiles import write_config, write_manifest
from tests.statefiles import write_state, ITEM_STATE, TAXONOMY_STATE


def _node(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "t"], check=True)
    init(["taxonomy", "capabilities", "work"], root, "repo")
    return root


@pytest.mark.parametrize("axis", ["taxonomy", "capabilities"])
def test_missing_target_is_explicit(tmp_path, axis):
    root = _node(tmp_path)
    assert validate(root, target=ValidationTarget(axis, "missing")) == [
        Finding("error", "missing", f"no such {axis} object")
    ]


def test_graph_problems_precede_target_resolution(tmp_path):
    root = _node(tmp_path)
    broken = tmp_path / "broken-node"
    broken.mkdir()
    write_config(broken, "id: broken-node\nid: dupe\n")
    config = yaml.safe_load((root / ".tcw/tcw-config.yaml").read_text())
    config["children"] = ["broken-node"]
    write_config(root, yaml.safe_dump(config, sort_keys=False))
    write_manifest(root, {"broken-node": os.path.relpath(broken, root)})
    problems = validate(root, target=ValidationTarget("taxonomy", "missing"))
    # TCW-107 Design 2.6: a problem of the folder an entry places is the
    # entry's, recorded against its manifest.
    assert problems and all(p.where.endswith(("tcw-config.yaml", "tcw-manifest.yaml"))
                            for p in problems)


def test_an_absent_connected_project_does_not_block_target_resolution(tmp_path):
    """The case above used to be spelled with a target that is simply not here.

    That is no longer a graph problem — a locator naming nothing on this machine
    is a fact about the checkout — so validation proceeds to the target instead
    of refusing before it.
    """
    root = _node(tmp_path)
    config = yaml.safe_load((root / ".tcw/tcw-config.yaml").read_text())
    config["children"] = ["missing"]
    write_config(root, yaml.safe_dump(config, sort_keys=False))
    write_manifest(root, {"missing": "missing-node"})
    assert validate(root, target=ValidationTarget("taxonomy", "missing")) == [
        Finding("error", "missing", "no such taxonomy object")
    ]


def test_target_scans_only_selected_yaml_and_links(tmp_path):
    root = _node(tmp_path)
    taxonomy = FsTaxonomyStore.open(root)
    taxonomy.add("Good", slug="good")
    taxonomy.add("Broken", slug="broken")
    (root / "docs/taxonomy/good/description.md").write_text("[bad](tcw://T/missing)\n")
    (root / "docs/taxonomy/broken/tcw-taxonomy.yaml").write_text("name: [\n")
    targeted = [str(f) for f in validate(root, target=ValidationTarget("taxonomy", "good"))]
    full = [str(f) for f in validate(root)]
    assert any("tcw://" in problem for problem in targeted)
    assert not any("broken/tcw-taxonomy.yaml" in problem for problem in targeted)
    assert any("broken/tcw-taxonomy.yaml" in problem for problem in full)


def test_target_reports_its_own_malformed_yaml(tmp_path):
    root = _node(tmp_path)
    FsCapabilitiesStore.open(root).add("broken")
    (root / "docs/capabilities/broken/tcw-capability.yaml").write_text("name: [\n")
    notes: list[str] = []
    problems = [str(f) for f in validate(
        root, target=ValidationTarget("capabilities", "broken"), notes=notes)]
    assert any("broken/tcw-capability.yaml" in problem for problem in problems)
    assert any("checks skipped" in note for note in notes), notes


def test_axis_semantics_are_object_local(tmp_path):
    root = _node(tmp_path)
    # Features carrying no vocabulary ref: `add` refuses them now, so write the
    # nodes directly — the point here is that `check` reports only the target.
    for slug in ("feature", "other"):
        d = root / "docs" / "taxonomy" / slug
        d.mkdir(parents=True)
        write_state(d / TAXONOMY_STATE, f"name: {slug}\nkind: Feature\nrelatesTo: []\n")
        (d / "description.md").write_text("")
    capability = FsCapabilitiesStore.open(root)
    capability.add("bad", status="Partial", allow_incomplete=True)
    capability.add("other", status="Blocked", allow_incomplete=True)
    assert any("Feature requires" in problem for problem in map(str, validate(root, target=ValidationTarget("taxonomy", "feature"))))
    assert not any("other" in problem for problem in map(str, validate(root, target=ValidationTarget("taxonomy", "feature"))))
    cap_problems = [str(f) for f in validate(root, target=ValidationTarget("capabilities", "bad"))]
    assert any("Partial requires Gaps" in problem for problem in cap_problems)
    assert not any("other" in problem for problem in cap_problems)


# -- one work item (TCW-73 Design 6.4; AC 24) ---------------------------------


def _spec_item(root: Path, name: str) -> Path:
    from tests.work.projects import write_item
    folder = write_item(root, name, {"title": name, "stage": "spec",
                                     "blocked-by": [f"repo.work/{name}-gone"]})
    (folder / "spec").mkdir()
    (folder / "spec" / "spec.md").write_text("See [x](tcw://C/nowhere).\n")
    (folder / "review").mkdir()
    (folder / "review" / "round-1.md").write_text("---\nverdict: accepted\n---\n")
    (folder / "capabilities.yaml").write_text("added: [x/y]\n")
    return folder


def test_one_work_item_reports_its_own_problems_only(tmp_path):
    root = _node(tmp_path)
    _spec_item(root, "2026-10-01-a")
    _spec_item(root, "2026-10-01-b")
    found = validate(root, target=ValidationTarget("work", "2026-10-01-a"))
    assert found and all(type(f) is Finding for f in found), found
    assert not any("2026-10-01-b" in f.where or "2026-10-01-b" in f.message
                   for f in found), found
    by_file = {Path(f.where).name: f for f in found}
    assert by_file["spec.md"].severity == "error" and "tcw://C/nowhere" in by_file["spec.md"].message
    assert by_file["round-1.md"].severity == "warning"
    assert by_file["capabilities.yaml"].severity == "error"
    assert by_file[ITEM_STATE].severity == "warning" and "2026-10-01-a-gone" in \
        by_file[ITEM_STATE].message
    assert len(found) == 4, found


def test_one_work_item_uses_the_item_it_is_given(tmp_path):
    """The caller's item decides the stage: a terminal one skips the records
    check that `tcw-work-item.yaml`'s stage would run."""
    from dataclasses import replace
    from tcw.work.open import open_backend
    root = _node(tmp_path)
    _spec_item(root, "2026-10-01-a")
    item = replace(open_backend(root).read("2026-10-01-a"), stage="discarded")
    found = validate(root, target=ValidationTarget("work", "2026-10-01-a", item=item))
    assert not any(Path(f.where).name == "capabilities.yaml" for f in found), found


def test_a_missing_work_item_is_explicit(tmp_path):
    root = _node(tmp_path)
    assert validate(root, target=ValidationTarget("work", "2026-10-01-none")) == [
        Finding("error", "2026-10-01-none", "no such work object")]


def test_one_jira_item_sharing_its_key_with_another_folder(tmp_path):
    """Review fix N6: the duplicate-key finding sits at the work store, not in
    the folder, and is still reported when it concerns the item validated."""
    from tests.work.jira.conftest import jira_config
    from tests.work.jira.fake import SITE
    from tests.work.projects import make_project
    root = make_project(tmp_path, "tcw", config=jira_config())
    for name in ("TCW-1-a", "TCW-1-b", "TCW-2-c"):
        folder = root / "docs" / "work" / name
        folder.mkdir(parents=True)
        key = name.rsplit("-", 1)[0]
        write_state(folder / ITEM_STATE, yaml.safe_dump({"ticket": f"{SITE}/browse/{key}"}))
    found = validate(root, target=ValidationTarget("work", "TCW-1-a"))
    assert any("the key TCW-1 names 2 folders" in f.message for f in found), found
    other = validate(root, target=ValidationTarget("work", "TCW-2-c"))
    assert not any("names 2 folders" in f.message for f in other), other
