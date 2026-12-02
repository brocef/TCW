"""The web app under either `record-layout` (TCW-183 Design 2.6, 4.3; AC 4's
web half): creating and editing a term and a capability gives the same
answers whichever layout the project keeps its records in, with
`declaredDescription` `null` and `""` counted the same, and under
`front-matter` the record stays one `description.md`."""

from __future__ import annotations

from pathlib import Path

from tests.recordlayout import DESCRIPTION, layout_project

#: Values that differ between two projects for reasons other than the layout:
#: revision tokens hash the files' bytes, and times are when they were written.
_VOLATILE = {"coreRevision", "revision", "modified", "modifiedAt"}


def _comparable(value):
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if key in _VOLATILE:
                continue
            if key == "declaredDescription" and item is None:
                item = ""
            out[key] = _comparable(item)
        return out
    if isinstance(value, list):
        return [_comparable(item) for item in value]
    return value


def _session(served) -> list:
    """Create a term and a capability, edit each, and read each back: every
    answer, in order."""
    answers = []

    def keep(answer):
        assert answer.status in (200, 201), answer.body
        answers.append(answer.json)
        return answer.json

    keep(served.post("/api/taxonomy", {"name": "Invoice"}))
    keep(served.post("/api/capabilities", {"path": "billing/charge", "name": "Charge",
                                           "status": "Missing"}))
    term = keep(served.get("/api/taxonomy/invoice"))
    keep(served.patch("/api/taxonomy/invoice", {
        "revision": term["coreRevision"],
        "fields": {"name": "Bill", "description": "A bill.\r\n\r\nNo final newline"}}))
    cap = keep(served.get("/api/capabilities/billing%2Fcharge"))
    keep(served.patch("/api/capabilities/billing%2Fcharge", {
        "revision": cap["coreRevision"], "fields": {"Status": "Supported"},
        "body": "Charges a bill.\n"}))
    cap = keep(served.get("/api/capabilities/billing%2Fcharge"))
    # A save of fields alone keeps the body as it is.
    keep(served.patch("/api/capabilities/billing%2Fcharge", {
        "revision": cap["coreRevision"], "fields": {"Priority": "P1"}}))
    keep(served.get("/api/taxonomy/invoice"))
    keep(served.get("/api/capabilities/billing%2Fcharge"))
    return answers


def test_ac4_the_web_app_answers_the_same_under_both_layouts(tmp_path, serve_project):
    state_file = serve_project(layout_project(tmp_path / "sf", "r", layout="state-file"))
    front_matter = serve_project(layout_project(tmp_path / "fm", "r",
                                                layout="front-matter"))
    expected = _session(state_file)
    got = _session(front_matter)
    for want, have in zip(expected, got):
        assert _comparable(have) == _comparable(want)
    assert len(got) == len(expected)
    # Under front-matter each record is one file, with the last edits in it.
    for folder in (Path(front_matter.root) / "docs" / "taxonomy" / "invoice",
                   Path(front_matter.root) / "docs" / "capabilities" / "billing" / "charge"):
        assert sorted(p.name for p in folder.iterdir()) == [DESCRIPTION], folder
    cap = (Path(front_matter.root) / "docs" / "capabilities" / "billing" / "charge"
           / DESCRIPTION).read_text()
    assert "Status: Supported" in cap and "Priority: P1" in cap, cap
    assert cap.endswith("---\n\nCharges a bill.\n"), cap
    term = (Path(front_matter.root) / "docs" / "taxonomy" / "invoice" / DESCRIPTION
            ).read_bytes()
    assert term.endswith(b"---\n\nA bill.\r\n\r\nNo final newline"), term


def test_a_stale_save_is_refused_under_front_matter(tmp_path, serve_project):
    """The revision token covers the one file (Design 4.3): an edit made on
    disk after the page read makes its save stale."""
    served = serve_project(layout_project(tmp_path, "r", layout="front-matter"))
    assert served.post("/api/taxonomy", {"name": "Invoice"}).status == 201
    revision = served.get("/api/taxonomy/invoice").json["coreRevision"]
    file = Path(served.root) / "docs" / "taxonomy" / "invoice" / DESCRIPTION
    file.write_text(file.read_text() + "Changed on disk.\n")
    answer = served.patch("/api/taxonomy/invoice", {"revision": revision,
                                                    "fields": {"name": "Bill"}})
    assert answer.status == 409, answer.body
