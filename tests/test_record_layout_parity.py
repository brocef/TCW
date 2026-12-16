"""Every command behaves the same under either `record-layout` (TCW-183
Goals; AC 4): one scenario of commands, run in a family kept as state files
and in one kept as front matter, gives the same exit codes, the same standard
output, and the same standard error once the files each names are replaced
by the record's id-path."""

from __future__ import annotations

import re
from pathlib import Path

from tests.recordlayout import layout_project
from tests.test_tree_inheritance import home, inherits, tcw  # noqa: F401  (fixtures)

#: A file of a record, by the store and the id-path of the record it is in.
_RECORD_FILE = re.compile(
    r"docs/(taxonomy|capabilities)/([^\s:,]+?)/(?:tcw-taxonomy\.yaml|tcw-capability\.yaml"
    r"|description\.md)")


def _family(base: Path, layout: str) -> Path:
    """`core` holds a term and a capability; `app` inherits both. Both
    projects keep their records in `layout`. Returns `app`."""
    core = layout_project(base, "core", layout=layout)
    app = layout_project(base, "app", layout=layout)
    inherits(app, core)
    return app


def _scenario(tcw, base: Path) -> list[tuple]:
    """The commands, in order, each as `(argv, code, out, err)`."""
    core, app = base / "core", base / "app"
    steps = [
        (core, ("taxonomy", "add", "Ledger"), "The book of accounts.\n"),
        (core, ("capabilities", "add", "cli/export", "Export"), "Exports the ledger.\n"),
        (app, ("taxonomy", "add", "Invoice", "--label", "team=billing"), "An invoice.\n"),
        (app, ("taxonomy", "add", "Paid", "--kind", "feature", "--vocab", "invoice"),
         "Settled.\r\n\r\nLine three, no final newline"),
        (app, ("capabilities", "add", "billing/charge", "Charge"),
         "Charges an [invoice](tcw://app.taxonomy/invoice).\n"),
        (app, ("capabilities", "set", "billing/charge", "--status", "Supported",
               "--field", "Subject=app.taxonomy/invoice"), ""),
        (app, ("capabilities", "show", "billing/charge"), ""),
        (app, ("capabilities", "show", "billing/charge", "--json"), ""),
        (app, ("taxonomy", "show", "paid", "--json"), ""),
        (app, ("taxonomy", "list"), ""),
        (app, ("capabilities", "list", "--scope", "up"), ""),
        (app, ("taxonomy", "set", "invoice", "--label", "owner=finance"), ""),
        (app, ("taxonomy", "set", "invoice", "--label", "team="), ""),
        (app, ("taxonomy", "set", "invoice", "--label", "team="), ""),
        (app, ("taxonomy", "show", "invoice"), ""),
        # An override of each inherited object, then reset and rm of one.
        (app, ("capabilities", "set", "core.capabilities/cli/export", "--status",
               "Partial"), ""),
        (app, ("capabilities", "show", "cli/export", "--json"), ""),
        (app, ("taxonomy", "set", "core.taxonomy/ledger", "--label", "team=books"), ""),
        (app, ("taxonomy", "show", "ledger", "--json"), ""),
        (app, ("capabilities", "reset", "cli/export"), ""),
        (app, ("capabilities", "show", "cli/export", "--json", "--scope", "up"), ""),
        (app, ("taxonomy", "rm", "ledger"), ""),
        (app, ("taxonomy", "show", "ledger", "--json", "--scope", "up"), ""),
        # A rename whose references are in a field and a link of one record.
        (app, ("taxonomy", "rename", "invoice", "bill"), ""),
        (app, ("capabilities", "show", "billing/charge", "--json"), ""),
        (app, ("taxonomy", "show", "paid", "--json"), ""),
        (app, ("capabilities", "move", "billing/charge", "--into", "money"), ""),
        (app, ("capabilities", "list"), ""),
        (app, ("taxonomy", "search", "settled"), ""),
        (app, ("capabilities", "rm", "money/charge"), ""),
        (app, ("capabilities", "list"), ""),
    ]
    charge = app / "docs" / "capabilities" / "billing" / "charge"
    ran = []
    for where, argv, stdin in steps:
        if argv[:3] == ("capabilities", "show", "billing/charge") and \
                not (charge / "resources").exists():
            _prepend_a_document(charge)
        result = tcw(where, *argv, stdin=stdin)
        ran.append((argv, result.code, _same(result.out, base), _same(result.err, base)))
    return ran


def _prepend_a_document(folder: Path) -> None:
    """Give the capability in `folder` a document in `resources/` and list it
    in `prependedDocs`, by hand, in whichever layout it is kept: no command
    sets that field."""
    (folder / "resources").mkdir()
    (folder / "resources" / "intro.md").write_text("First, an introduction.\n")
    field = "prependedDocs:\n- resources/intro.md\n"
    state = folder / "tcw-capability.yaml"
    if state.is_file():
        state.write_text(state.read_text() + field)
        return
    desc = folder / "description.md"
    text = desc.read_text()
    head, sep, body = text.partition("\n---\n")
    desc.write_text(head + "\n" + field.rstrip("\n") + sep + body)


def _same(text: str, base: Path) -> str:
    """`text` with what only says which file of a record was meant taken
    out: the test's folder, each record file's name (and a line number in
    it, which the front matter's lines shift), a line naming a record that
    was named already because two of its files were, and one record's two
    `rewrote` lines,
    its state file's and its description's, joined as the one line a
    front-matter record's single file gets."""
    for spelled in (base.resolve().as_posix(), str(base.resolve()), base.as_posix(), str(base)):
        text = text.replace(spelled, "<base>")
    text = _RECORD_FILE.sub(lambda m: f"<{m.group(1)}:{m.group(2)}>", text)
    text = re.sub(r"(<(?:taxonomy|capabilities):[^>]+>):\d+:", r"\1:", text)
    lines: list[str] = []
    for line in text.splitlines():
        if (lines and lines[-1] == line) or \
                (re.match(r"(wrote|removed) <", line) and line in lines):
            continue
        head, _, rest = line.partition(": ")
        if lines and line.startswith("rewrote <") and lines[-1].startswith(head + ": "):
            lines[-1] += ", " + rest
            continue
        lines.append(line)
    return "\n".join(lines)


def test_ac4_the_scenario_is_the_same_under_both_layouts(tmp_path, tcw):
    state_file = _family(tmp_path / "sf", "state-file")
    front_matter = _family(tmp_path / "fm", "front-matter")
    expected = _scenario(tcw, state_file.parent)
    got = _scenario(tcw, front_matter.parent)
    # Every step ran as the scenario means it to, in the layout it was built for.
    assert all(code == 0 for _, code, _, _ in expected), \
        [(argv, code, err) for argv, code, _, err in expected if code]
    for want, have in zip(expected, got):
        assert have == want, (want[0], have, want)
    # And the second layout really is front matter.
    assert not list((tmp_path / "fm").rglob("tcw-taxonomy.yaml"))
    assert not list((tmp_path / "fm").rglob("tcw-capability.yaml"))
    assert list((tmp_path / "sf").rglob("tcw-taxonomy.yaml"))


def test_ac4_clearing_a_label_twice_writes_nothing_the_second_time(tmp_path, tcw):
    for layout in ("state-file", "front-matter"):
        app = layout_project(tmp_path / layout, "app", layout=layout)
        assert tcw(app, "taxonomy", "add", "Invoice", "--label", "team=billing",
                   stdin="").code == 0
        assert "wrote" in tcw(app, "taxonomy", "set", "invoice", "--label", "team=").err
        again = tcw(app, "taxonomy", "set", "invoice", "--label", "team=")
        assert again.code == 0 and "wrote" not in again.err, (layout, again)
