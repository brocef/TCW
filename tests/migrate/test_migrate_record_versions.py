"""What `tcw migrate` and a rename do with a migration record or a progress
record this TCW cannot read (TCW-152): nothing is written over it, and the
message says why."""

from __future__ import annotations

import pytest
import yaml

from tcw import __version__
from tcw.migrate import progress
from tcw.migrate.record import RECORD
from tests.migrate.test_migrate_execute import hand_plan, run, three_x, tree  # noqa: F401
from tests.migrate.test_migrate_overrides import C, OV, app, core, migrate, record
from tests.objectcli import tcw  # noqa: F401  (a fixture)

MAJOR, MINOR, _ = __version__.split(".")
NEWER = f"{MAJOR}.{int(MINOR) + 1}.0"
OLD_IDS = "capability-ids:\n  cap-000000: old/place\n"
PAY = {f"{C}/pay/meta.yaml": "id: cap-ccc333\nname: Pay\nStatus: Supported\n"}

#: What is in the record, and what B21 says of it.
UNUSABLE = {
    "newer": (f"tcw-version: {NEWER}\n{OLD_IDS}later: kept\n",
              f"was written by TCW {MAJOR}.{int(MINOR) + 1} (tcw-version {NEWER}), newer than "
              f"this TCW ({__version__}); upgrade TCW; then run 'tcw migrate' again"),
    "not YAML": (f"tcw-version: 4.0.0\n{OLD_IDS}  broken: [\n", "cannot be read: "),
    "not a mapping": ("- cap-000000\n", "it must be a mapping"),
    "no version": (OLD_IDS, "has no tcw-version"),
    "a malformed version": (f"tcw-version: 4\n{OLD_IDS}", "must be a TCW version"),
    "a section twice": (f"tcw-version: 4.0.0\n{OLD_IDS}capability-ids:\n  cap-1: a\n",
                        "duplicate key: 'capability-ids'"),
    "a section of text": ("tcw-version: 4.0.0\ncapability-ids: some text\n",
                          "capability-ids must be a mapping"),
    "a section of the wrong kind": (f"tcw-version: 4.0.0\n{OLD_IDS}removed: {{a: b}}\n",
                                    "removed must be a list"),
    "only comments": ("# cap-000000: old/place\n", "has no tcw-version"),
    "a date that cannot be": (f"tcw-version: 4.0.0\n{OLD_IDS}when: 2026-13-45\n",
                              "cannot be read: "),
}


@pytest.fixture(params=UNUSABLE)
def unusable(request):
    return UNUSABLE[request.param]


def b21(ran) -> str:
    """The run's one blocker."""
    import re
    [line] = [l.strip() for l in ran.err.splitlines() if re.match(r"  B\d+ ", l)]
    assert line.startswith("B21 "), line
    return line


def test_a_record_that_cannot_be_read_is_not_written_over(tcw, tmp_path, unusable):
    text, why = unusable
    root = app(tmp_path, {**PAY, RECORD: text}, "id: app\n")
    before = tree(root)
    line = b21(migrate(tcw, root, 3))
    assert line.startswith(f"B21 {RECORD}: ") and why in line, line
    assert tree(root) == before


@pytest.mark.parametrize("version", ["4.0.0", f"{MAJOR}.{MINOR}.99"])
def test_a_record_of_an_older_tcw_or_another_patch_is_added_to(tcw, tmp_path, version):
    root = app(tmp_path, {**PAY, RECORD: f"tcw-version: {version}\n{OLD_IDS}"}, "id: app\n")
    migrate(tcw, root)
    assert record(root)["capability-ids"] == {"cap-000000": "old/place", "cap-ccc333": "pay"}


def test_what_else_the_record_holds_is_kept(tcw, tmp_path):
    root = app(tmp_path, {**PAY, RECORD: f"tcw-version: 4.0.0\n{OLD_IDS}moved:\nnote: by hand\n"},
               "id: app\n")
    migrate(tcw, root)
    assert record(root)["note"] == "by hand"
    assert record(root)["capability-ids"] == {"cap-000000": "old/place", "cap-ccc333": "pay"}


def test_a_run_with_nothing_to_add_is_not_stopped(tcw, tmp_path, unusable):
    root = app(tmp_path, {RECORD: unusable[0]}, "id: app\n")
    migrate(tcw, root)
    assert (root / RECORD).read_text() == unusable[0]


def test_a_source_s_record_that_cannot_be_read_is_named(tcw, tmp_path, unusable):
    text, why = unusable
    base = core(tmp_path)
    root = app(tmp_path, {f"{C}/ov/login/meta.yaml": OV.format(pointer="cap-aaa111")})
    migrate(tcw, base)
    (base / RECORD).write_text(text)
    before = tree(root)
    line = b21(migrate(tcw, root, 3))
    assert line.startswith(f"B21 {(base / RECORD).as_posix()}: ") and why in line, line
    assert tree(root) == before


def test_a_source_s_record_is_needed_only_for_a_reference_to_it(tcw, tmp_path, unusable):
    """No override: the record is read only to follow what it moved."""
    text, why = unusable
    base = core(tmp_path)
    root = app(tmp_path, {"docs/taxonomy/till/meta.yaml": "name: Till\nkind: Vocabulary\n",
                          "docs/taxonomy/till/description.md": "Words.\n"})
    other = tmp_path / "other"
    import shutil
    shutil.copytree(root, other)
    migrate(tcw, base)
    (base / RECORD).write_text(text)
    migrate(tcw, root)                                   # nothing names core's capabilities
    (other / "docs/taxonomy/till/description.md").write_text(
        "See [it](tcw://core/C/auth/login).\n")
    before = tree(other)
    line = b21(migrate(tcw, other, 3))
    assert line.startswith(f"B21 {(base / RECORD).as_posix()}: ") and why in line, line
    assert tree(other) == before


def kept(root, **changes) -> dict:
    """`root` with a progress record of `hand_plan`, its top keys changed (a
    value of None: removed), and what is in the folder."""
    data = {**yaml.safe_load(progress.dump(hand_plan(root))),
            **{key.replace("_", "-"): value for key, value in changes.items()}}
    (root / ".tcw").mkdir()
    (root / progress.PROGRESS).write_text(yaml.safe_dump(
        {key: value for key, value in data.items() if value is not None}, sort_keys=False))
    return tree(root)


@pytest.mark.parametrize("steps", ["known", "unknown"])
def test_a_newer_tcw_s_progress_record_is_left_to_that_tcw(tmp_path, run, steps):  # noqa: F811
    root = three_x(tmp_path / "app")
    changes = {"steps": {"another": "shape"}} if steps == "unknown" else {}
    before = kept(root, tcw_version=NEWER, **changes)
    refused = run(root)
    assert refused.code == 3
    [line] = [l.strip() for l in refused.err.splitlines() if l.startswith("  B17 ")]
    assert line == (f"B17 {progress.PROGRESS}: was written by TCW {MAJOR}.{int(MINOR) + 1} "
                    f"(tcw-version {NEWER}), newer than this TCW ({__version__}); upgrade TCW; "
                    f"then run 'tcw migrate' again to finish the run")
    assert tree(root) == before


@pytest.mark.parametrize("version", [None, "four"])
def test_a_progress_record_with_no_version_is_none_tcw_migrate_wrote(tmp_path, run,  # noqa: F811
                                                                     version):
    root = three_x(tmp_path / "app")
    before = kept(root, tcw_version=version)
    refused = run(root)
    assert refused.code == 3 and tree(root) == before
    assert "is not a progress record tcw migrate wrote ('tcw-version')" in refused.err


def test_a_progress_record_of_an_older_tcw_is_followed(tmp_path, run):  # noqa: F811
    root = three_x(tmp_path / "app")
    kept(root, tcw_version="4.0.0")
    assert run(root).code == 0
    assert not (root / progress.PROGRESS).exists()


def test_a_capability_is_not_renamed_past_a_record_that_cannot_be_read(tcw, tmp_path, unusable):
    root = app(tmp_path, {**PAY, f"{C}/shop/meta.yaml": "name: Shop\nStatus: Supported\n",
                          f"{C}/shop/sell/meta.yaml": "name: Sell\nStatus: Supported\n",
                          "docs/taxonomy/till/meta.yaml": "name: Till\n"
                                                                 "kind: Vocabulary\n"},
               "id: app\ntaxonomy:\n  path: docs/taxonomy\n")
    migrate(tcw, root)
    (root / RECORD).write_text(unusable[0])
    before = tree(root)
    for change in (["rename", "pay", "charge"], ["move", "pay", "--into", "shop"],
                   ["move", "shop/sell", "--top"]):
        refused = tcw(["capabilities", *change], root)
        assert refused.code == 1 and "tcw-migration.yaml: " in refused.err, refused
        assert tree(root) == before
    done = tcw(["taxonomy", "rename", "till", "desk"], root)
    assert done.code == 0, done
