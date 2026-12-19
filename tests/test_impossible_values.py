"""A date or a store's path that cannot exist stops no other finding, and each
fault is said once (TCW-254). The helpers, and the `tcw` and `home` fixtures,
are `tests/test_tree_inheritance.py`'s."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.projectfiles import config_file, write_config, write_manifest
from tests.statefiles import CAPABILITY_STATE
from tests.test_tree_inheritance import (capability, findings, home, project,  # noqa: F401
                                         tcw)

BAD = "2026-13-45"
REASON = "month must be in 1..12"
ITEM = "tcw-version: 4.0.0\ntitle: {title}\nstage: {stage}\n"


def item(root: Path, name: str, *, stage: str = "spec", more: str = "") -> Path:
    folder = root / "docs" / "work" / f"2026-12-18-{name}"
    folder.mkdir(parents=True)
    (folder / "tcw-work-item.yaml").write_text(
        ITEM.format(title=name.title(), stage=stage) + more, encoding="utf-8")
    return folder


@pytest.fixture
def shop(tmp_path) -> Path:
    """A project with one fault of its own: an item whose stage is no stage."""
    root = project(tmp_path, "shop", stores=("taxonomy", "capabilities", "work"))
    item(root, "other", stage="nonsense")
    item(root, "dated")
    item(root, "sound")
    capability(root, "whole", name="Whole", Status="Supported", description="Text.")
    return root


def errors_at(ran, where: str) -> list[str]:
    assert "Traceback" not in ran.err, ran
    return [line for line in findings(ran) if line.startswith(f"error: {where}")]


def add_line(file: Path, line: str) -> None:
    file.write_text(file.read_text(encoding="utf-8") + line + "\n", encoding="utf-8")


DATED = "docs/work/2026-12-18-dated"


@pytest.mark.parametrize("file, line", [
    (f"docs/capabilities/whole/{CAPABILITY_STATE}", f"Gaps: {BAD}"),
    (f"{DATED}/tcw-work-item.yaml", f"due: {BAD}"),
    (f"{DATED}/capabilities.yaml", f"changed: [{BAD}]"),
])
def test_an_impossible_date_is_an_error_at_its_file_beside_the_others(shop, tcw, file,
                                                                     line):
    if not (shop / file).exists():
        (shop / file).write_text("")
    add_line(shop / file, line)
    ran = tcw(shop, "validate")
    assert ran.code == 1, ran
    assert REASON in ran.out and file.rpartition("/")[2] in ran.out, ran
    assert f"line {(shop / file).read_text().count(chr(10))}" in ran.out, ran
    assert [f for f in findings(ran) if "2026-12-18-other" in f], ran


def test_an_impossible_date_in_the_configuration_names_the_file(shop, tcw):
    add_line(config_file(shop), f"x: {BAD}")
    ran = tcw(shop, "validate")
    said = ran.out + ran.err
    assert ran.code == 1 and REASON in said and "tcw-config.yaml" in said, ran


def test_the_board_treats_a_date_as_it_treats_a_syntax_error(shop, tcw):
    file = shop / DATED / "tcw-work-item.yaml"
    sound = file.read_text()
    runs = []
    for line in ("due: [", f"due: {BAD}"):
        file.write_text(f"{sound}{line}\n")
        ran = tcw(shop, "work", "list")
        assert "dated" in ran.out + ran.err and "sound" not in ran.out, ran
        runs.append((ran.code, ran.out))
    assert runs[0] == runs[1]


def test_a_path_with_an_unknown_user_is_one_error(shop, tcw):
    """The other finding is a capability's: any error in the configuration
    leaves out the work checks, which read it."""
    capability(shop, "odd", name="Odd", Status="Nonsense", description="Text.")
    write_config(shop, "id: shop\ntaxonomy:\n  path: ~nosuchuser/x\n")
    ran = tcw(shop, "validate")
    assert len([f for f in findings(ran) if "taxonomy" in f]) == 1, ran
    assert [f for f in findings(ran) if "Nonsense" in f], ran


@pytest.mark.parametrize("axis", ["taxonomy", "capabilities"])
def test_a_path_that_names_a_file_is_one_error(shop, tcw, axis):
    (shop / "plain.txt").write_text("x")
    write_config(shop, f"id: shop\n{axis}:\n  path: plain.txt\n")
    ran = tcw(shop, "validate")
    said = [f for f in findings(ran) if "plain.txt" in f]
    assert len(said) == 1 and said[0].count("tcw-config.yaml") == 1, ran


def test_an_unknown_project_is_one_error_and_a_note(shop, tcw):
    write_config(shop, "id: shop\ntaxonomy:\n  path: tcw://nowhere.path/x\n")
    ran = tcw(shop, "validate")
    assert len([f for f in findings(ran) if "'nowhere'" in f]) == 1, ran
    assert NOTE not in ran.err and ran.code == 1, ran


NOTE = "Subject and Feature of the capabilities not checked"
WRONG = ["~nosuchuser/x", "plain.txt", "tcw://nowhere.path/x", "tcw://shop.taxonomy/money",
         "tcw://shop.path/docs/taxonomy/../../.."]


def with_a_subject(shop: Path) -> None:
    (shop / "plain.txt").write_text("x")
    capability(shop, "pay", name="Pay", Status="Supported", description="Text.",
               Subject=["shop.taxonomy/money"])
    capability(shop, "odd", name="Odd", Status="Nonsense", description="Text.")


@pytest.mark.parametrize("path", WRONG)
def test_a_wrong_taxonomy_is_said_once_beside_a_capability_that_names_it(shop, tcw, path):
    """The capabilities are checked all the same, but for what they name in
    the taxonomy, and a note says so."""
    with_a_subject(shop)
    write_config(shop, f"id: shop\ntaxonomy:\n  path: {path}\n")
    ran = tcw(shop, "validate")
    assert ran.code == 1 and "Traceback" not in ran.err, ran
    assert len([f for f in findings(ran) if "taxonomy" in f]) == 1, ran
    assert [f for f in findings(ran) if "Nonsense" in f], ran
    assert ran.err.count(NOTE) == 1, ran


def test_the_note_is_not_printed_for_a_sound_taxonomy(shop, tcw):
    with_a_subject(shop)
    assert NOTE not in tcw(shop, "validate").err


@pytest.mark.parametrize("path", WRONG)
def test_a_check_of_one_capability_still_says_the_taxonomy_is_wrong(shop, path):
    """What a save in the web app shows: nothing else says it there."""
    from tcw.validate import ValidationTarget, validate
    with_a_subject(shop)
    write_config(shop, f"id: shop\ntaxonomy:\n  path: {path}\n")
    notes: list[str] = []
    found = validate(shop, target=ValidationTarget("capabilities", "pay"), notes=notes)
    assert ["Subject and Feature not checked" in f.message for f in found] == [True], found
    assert notes == []


@pytest.mark.parametrize("repository, reason", [
    ("{url: 5}", "repository.url"), ("[]", "repository")])
def test_another_fault_of_the_taxonomy_is_not_taken_for_its_path(shop, tcw, repository,
                                                                 reason):
    """The configuration checks say what is wrong with the path; that the
    declaration beside it is wrong too was said by the capabilities alone."""
    with_a_subject(shop)
    write_config(shop, "id: shop\ntaxonomy:\n  path: /nonexistent/x\n"
                       f"  repository: {repository}\n")
    ran = tcw(shop, "validate")
    assert [f for f in findings(ran) if reason in f], ran


def test_the_capabilities_are_checked_though_the_taxonomys_project_is_absent(shop, tcw):
    """Nothing is wrong, so it is no error; the rest is checked all the same."""
    with_a_subject(shop)
    write_config(shop, "id: shop\nparents:\n  - {id: away, inherit: none}\n"
                       "taxonomy:\n  path: tcw://away.path/docs/taxonomy\n")
    write_manifest(shop, {"away": {"path": "../away"}})
    ran = tcw(shop, "validate")
    assert [f for f in findings(ran) if "Nonsense" in f], ran
    assert [f for f in findings(ran) if f.startswith("unresolved:")
            and "Subject and Feature not checked" in f], ran
    assert not [f for f in findings(ran) if f.startswith("error:") and "away" in f], ran
