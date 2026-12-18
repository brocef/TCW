"""TCW-5 through the command line, over real files: an item cannot leave
implementation with a declared change that was not made."""

import pytest

from tcw import exit as codes
from tcw.store.fs import init
from tcw.validate import ValidationTarget, validate
from tests.test_capabilities_rm import write_cap
from tests.work.projects import make_project
from tests.work.test_stage_bookends import run


def test_tcw5_a_declared_change_from_start_to_finish(tmp_path, monkeypatch, capsys):
    root = make_project(tmp_path, "app")
    init(["capabilities"], root)
    write_cap(root, "x", Status="Supported", body="Before.")
    tcw = lambda *argv: run(list(argv), root, monkeypatch, capsys)
    slug = tcw("work", "new", "Refund a payment")[1].strip()
    folder = root / "docs" / "work" / slug.split("/", 1)[1]
    (folder / "capabilities.yaml").write_text("changed: [app.capabilities/x]\n")
    assert tcw("work", "advance", slug, "--to", "implement", "--force", "--reason", "r")[0] == 0
    assert (folder / "capabilities-start.yaml").is_file()
    code, out, err = tcw("validate")
    assert code == 0, out + err              # one of the item's own files
    code, out, err = tcw("work", "advance", slug)
    assert (code, out) == (codes.REFUSED, "") and "app.capabilities/x" in err
    write_cap(root, "x", Status="Supported", body="After.")
    code, out, err = tcw("work", "advance", slug)
    assert code == 0 and "not compared" not in err, err


def test_tcw5_the_move_names_the_file_it_writes(tmp_path, monkeypatch, capsys):
    root = make_project(tmp_path, "app")
    slug = run(["work", "new", "A"], root, monkeypatch, capsys)[1].strip()
    (root / "docs" / "work" / slug.split("/", 1)[1] / "capabilities.yaml").write_text("new: []\n")
    err = run(["work", "advance", slug, "--to", "implement", "--force", "--reason", "r"],
              root, monkeypatch, capsys)[2]
    assert any(line.startswith("wrote ") and line.endswith("capabilities-start.yaml")
               for line in err.splitlines()), err


@pytest.mark.parametrize("declared", [True, False])
def test_tcw5_validate_reports_a_starts_file_that_cannot_be_read(
        tmp_path, monkeypatch, capsys, declared):
    root = make_project(tmp_path, "app")
    slug = run(["work", "new", "A"], root, monkeypatch, capsys)[1].strip()
    folder = root / "docs" / "work" / slug.split("/", 1)[1]
    if declared:
        (folder / "capabilities.yaml").write_text("new: []\n")
    (folder / "capabilities-start.yaml").write_text("schema: 9\n")
    code, out, err = run(["validate"], root, monkeypatch, capsys)
    assert code == 1 and (out + err).count("capabilities-start.yaml: must hold") == 1, \
        out + err
    # What the web app asks after it saves one of the item's files.
    found = validate(root, target=ValidationTarget("work", slug.split("/", 1)[1]))
    assert [f.message for f in found
            if f.message.startswith("capabilities-start.yaml: must hold")], found


def test_tcw5_a_record_that_cannot_be_read_does_not_stop_the_move(
        tmp_path, monkeypatch, capsys):
    """Its stage is set by then, so the rest of the move has to go on; the
    gate then refuses to call the record changed."""
    root = make_project(tmp_path, "app", config={"stages": {"implement": {
        "post": [{"command": "touch hook-ran"}]}}})
    init(["capabilities"], root)
    write_cap(root, "x", Status="Supported")
    [state] = (root / "docs" / "capabilities").rglob("tcw-capability.yaml")
    state.write_text("tcw-version: 99.0.0\nStatus: Supported\n")
    slug = run(["work", "new", "A"], root, monkeypatch, capsys)[1].strip()
    (root / "docs" / "work" / slug.split("/", 1)[1] / "capabilities.yaml").write_text(
        "changed: [app.capabilities/x]\n")
    code, out, err = run(["work", "advance", slug, "--to", "implement", "--force",
                          "--reason", "r"], root, monkeypatch, capsys)
    assert (code, out.strip()) == (0, "implement"), err
    assert (root / "hook-ran").exists()
    code, out, err = run(["work", "advance", slug], root, monkeypatch, capsys)
    assert code == codes.REFUSED and "could not be checked" in err, err
