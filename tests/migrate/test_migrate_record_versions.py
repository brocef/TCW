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
}


@pytest.fixture(params=UNUSABLE)
def unusable(request):
    return UNUSABLE[request.param]


def b21(ran) -> str:
    [line] = [l.strip() for l in ran.err.splitlines() if l.startswith("  B21 ")]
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
    root = app(tmp_path, {**PAY, "docs/taxonomy/till/meta.yaml": "name: Till\n"
                                                                 "kind: Vocabulary\n"},
               "id: app\ntaxonomy:\n  path: docs/taxonomy\n")
    migrate(tcw, root)
    (root / RECORD).write_text(unusable[0])
    before = tree(root)
    refused = tcw(["capabilities", "rename", "pay", "charge"], root)
    assert refused.code == 1 and "tcw-migration.yaml: " in refused.err, refused
    assert tree(root) == before
    done = tcw(["taxonomy", "rename", "till", "desk"], root)
    assert done.code == 0, done
