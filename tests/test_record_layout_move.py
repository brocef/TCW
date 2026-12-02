"""Renames and moves under `record-layout: front-matter` (TCW-183 Design 2.5,
4.5, 4.6; AC 4's move fixture and AC 7's move half)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.recordlayout import (DESCRIPTION, front_matter_text, layout_project,
                                write_record)
from tests.test_tree_inheritance import home, tcw  # noqa: F401  (fixtures)

BODY = ("Bills a customer for an [invoice](tcw://app.taxonomy/invoice).\r\n"
        "\r\nNo final newline here")


def _project(tmp_path: Path, layout: str) -> Path:
    app = layout_project(tmp_path, "app", layout=layout)
    write_record(app, "taxonomy", "invoice", layout=layout, description="An invoice.\n",
                 name="Invoice", kind="Vocabulary", id="invoice")
    write_record(app, "capabilities", "billing/charge", layout=layout, description=BODY,
                 name="Charge", Status="Missing", Subject=["app.taxonomy/invoice"])
    return app


def test_a_rename_rewrites_a_field_and_a_link_in_one_description(tmp_path, tcw):
    app = _project(tmp_path, "front-matter")
    file = app / "docs" / "capabilities" / "billing" / "charge" / DESCRIPTION
    ran = tcw(app, "taxonomy", "rename", "invoice", "bill")
    assert ran.code == 0, ran
    text = file.read_text(encoding="utf-8", newline="")
    assert "- app.taxonomy/bill\n" in text, text
    assert "app.taxonomy/invoice" not in text, text
    assert text.endswith(BODY.replace("app.taxonomy/invoice", "app.taxonomy/bill")), text
    assert text.count("---\n") == 2
    # The renamed term's own id, kept in its front matter, follows its name.
    own = (app / "docs" / "taxonomy" / "bill" / DESCRIPTION).read_text()
    assert "id: bill\n" in own and own.endswith("---\n\nAn invoice.\n"), own
    # One write of the capability's file, naming both changes.
    writes = [line for line in ran.err.splitlines()
              if line.startswith(("wrote", "rewrote")) and "billing/charge" in line]
    assert len(writes) == 1, ran.err
    assert "Subject app.taxonomy/invoice -> app.taxonomy/bill" in writes[0]
    assert "link tcw://app.taxonomy/invoice -> tcw://app.taxonomy/bill" in writes[0]


def test_the_same_rename_under_state_file_rewrites_both_files(tmp_path, tcw):
    app = _project(tmp_path, "state-file")
    folder = app / "docs" / "capabilities" / "billing" / "charge"
    assert tcw(app, "taxonomy", "rename", "invoice", "bill").code == 0
    assert "app.taxonomy/bill" in (folder / "tcw-capability.yaml").read_text()
    assert "tcw://app.taxonomy/bill" in (folder / DESCRIPTION).read_text()


@pytest.mark.parametrize("layout,make", [
    ("front-matter", "half"), ("state-file", "half"),
    ("front-matter", "other"), ("state-file", "other"),
    ("front-matter", "no-front-matter"),
])
def test_a_move_is_refused_while_a_record_cannot_be_read(tmp_path, tcw, layout, make):
    app = _project(tmp_path, layout)
    folder = app / "docs" / "taxonomy" / "stray"
    other = "state-file" if layout == "front-matter" else "front-matter"
    if make == "half":
        write_record(app, "taxonomy", "stray", layout="state-file", description=None,
                     name="Stray", kind="Vocabulary")
        (folder / DESCRIPTION).write_text(front_matter_text({"name": "Stray"}, ""))
        words = "half converted"
    elif make == "other":
        write_record(app, "taxonomy", "stray", layout=other, description="",
                     name="Stray", kind="Vocabulary")
        words = f"this record is in the {other} layout"
    else:
        folder.mkdir()
        (folder / DESCRIPTION).write_text("Plain words, no front matter.\n")
        words = "has no front matter"
    before = {p: p.read_bytes() for p in app.rglob("*") if p.is_file() and ".git" not in p.parts}
    ran = tcw(app, "taxonomy", "rename", "invoice", "bill")
    assert ran.code != 0, ran
    assert "not moving" in ran.err and words in ran.err, ran
    after = {p: p.read_bytes() for p in app.rglob("*") if p.is_file() and ".git" not in p.parts}
    assert after == before
