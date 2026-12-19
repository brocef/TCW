"""The forms in which Markdown makes a link of a `tcw://` address (TCW-260):
each is checked by `tcw validate`, and rewritten by a rename."""

from __future__ import annotations

import time

import pytest

from tcw.links import find_links
from tcw.validate import links_outside_code
from tests.objectcli import findings, obj, project, tcw  # noqa: F401  (a fixture)

GONE = "tcw://demo.taxonomy/never-was"
TERM = "docs/taxonomy/till/description.md"

#: One link each, `X` its address. The web app's library, `marked`, displays
#: every one of them as a link.
FORMS = {
    "plain": "[a](X)",
    "image": "![a](X)",
    "double-quoted title": '[a](X "t")',
    "single-quoted title": "[a](X 't')",
    "title in parentheses": "[a](X (t))",
    "parenthesis in the title": '[a](X "a) b")',
    "escaped quote in the title": r'[a](X "a \" b")',
    "code in the title": '[a](X "a `b` c")',
    "title on the next line": '[a](X\n"t")',
    "address on the next line": "[a](\nX)",
    "angle brackets": "[a](<X>)",
    "angle brackets and title": '[a](<X> "t")',
    "spaces": "[a]( X )",
    "automatic": "<X>",
    "definition": "[d][ref]\n\n[ref]: X",
    "definition, angle brackets and title": '[d][ref]\n\n[ref]: <X> "t"',
    "definition, address on the next line": "[d][ref]\n\n[ref]:\n  X",
    "definition, title on the next line": '[d][ref]\n\n[ref]: X\n  "t"',
    "definition in a quote": "[d][ref]\n\n> [ref]: X",
    "definition in a list": "[d][ref]\n\n- [ref]: X",
    "definition in a numbered list": "[d][ref]\n\n1. [ref]: X",
    "title on the next line of a quote": '> [a](X\n> "t")',
    "definition over two lines of a quote": "> [d][ref]\n>\n> [ref]:\n> X",
    "title over two lines": '[a](X "t\nu")',
    "title with an escaped line end": '[a](X "t\\\nu")',
}
forms = pytest.mark.parametrize("form", FORMS.values(), ids=FORMS)


def described(tmp_path, text: str):
    """A project whose term `till` is described by `text`, beside `desk`."""
    root = project(tmp_path, work={})
    obj(root, "taxonomy", "desk", name="Desk")
    (obj(root, "taxonomy", "till", name="Till") / "description.md").write_text(
        text, encoding="utf-8")
    return root


@forms
def test_a_missing_target_is_one_error(tcw, tmp_path, form):  # noqa: F811
    ran = tcw(["validate"], described(tmp_path, f"One.\n\n{form.replace('X', GONE)}\n"))
    assert ran.code == 1 and findings(ran) == [
        f"error: {TERM}: {GONE} → no taxonomy entry demo.taxonomy/never-was"], ran


@forms
def test_an_existing_target_is_none(tcw, tmp_path, form):  # noqa: F811
    ran = tcw(["validate"], described(tmp_path, form.replace("X", "tcw://demo.taxonomy/desk")))
    assert (ran.code, ran.out) == (0, ""), ran


@forms
def test_a_rename_changes_the_address_alone(tcw, tmp_path, form):  # noqa: F811
    root = described(tmp_path, f"One.\n\n{form.replace('X', 'tcw://demo.taxonomy/desk')}\n")
    ran = tcw(["taxonomy", "rename", "desk", "table"], root)
    assert ran.code == 0 and "not rewritten" not in ran.out.replace(
        "references in other projects are not rewritten", ""), ran
    assert (root / TERM).read_text(encoding="utf-8") == \
        f"One.\n\n{form.replace('X', 'tcw://demo.taxonomy/table')}\n"


@pytest.mark.parametrize("text", [
    *(f"`{form}`" for name, form in FORMS.items() if "code" not in name and "\n" not in form),
    *(f"```\n{form}\n```" for form in FORMS.values()),
    "X", "See X.", '<a href="X">a</a>',                  # no Markdown link
    "[a](X b)", "[a](X", '[a](X "t)', "[a](<X)",         # none either: displayed as text
    "[^1]: X", "[ref]: X and more", "[ref]: X<!-- tcw: known-missing -->x",
    r"\<X>", "a [ref]: X",
    '[a](X "t\n\nu")', '[a](X "t\n \t\nu")',             # an empty line ends a title
    "`a](X`)", '[a](X "`t")`',                          # one end in code
])
def test_what_is_no_link_is_not_read(text):
    assert list(links_outside_code(text.replace("X", GONE))) == []


@pytest.mark.parametrize("form", [
    '[a](X\r\n"t")', "[d][ref]\r\n\r\n[ref]: X\r\n", "[ref]:\r\nX\r\n[b]: Y\r\n",
    '> [a](X\r\n> "t")'])
def test_a_file_with_windows_line_ends_is_read_the_same(form):
    """`find_links` itself: Python's own reading of a file turns them into
    `\\n`, and a rename reads the bytes."""
    text = form.replace("X", GONE)
    (link,) = find_links(text)
    assert link.address == GONE and text[link.start:link.end] == GONE


@pytest.mark.parametrize("piece", ["](tcw://x", "](tcw://x) `"])
def test_many_unfinished_links_outside_code_are_read_fast(piece):
    began = time.process_time()
    list(links_outside_code(piece * 100_000))
    assert time.process_time() - began < 5


def test_many_links_beside_much_code_are_read_in_one_pass():
    """Each link was once compared with every code span."""
    began = time.process_time()
    text = "`code` [a](tcw://p.taxonomy/a) `[b](tcw://p.taxonomy/b)`\n" * 20_000
    assert len(list(links_outside_code(text))) == 20_000
    assert time.process_time() - began < 5


def test_links_come_in_the_order_of_the_file():
    text = ('[r]: tcw://p.taxonomy/a\n\n[b](tcw://p.taxonomy/b "t") <TCW://p.taxonomy/c> '
            "[![d](tcw://p.taxonomy/d)](<tcw://p.taxonomy/e>)\n")
    found = list(links_outside_code(text))
    assert [link.address[-1] for link in found] == list("abcde")
    assert all(text[link.start:link.end] == link.address for link in found)
    assert [text[link.end:link.after] for link in found] == ["", ' "t")', ">", ")", ">)"]


@pytest.mark.parametrize("piece", [
    "](", "](<", '"', "<", "[", "](tcw://x ", '](tcw://x "', "](tcw://x '", "](tcw://x (",
    "](<tcw://x", "<tcw://x", "[a]: ", "[a", "> ", "- ", "1. ", "\\", "](\n", " ", "\t",
    "](tcw://x", "](tcw://x]", "](tcw://x \"\\", "\n[a]:", "\n[a]: tcw://x \"", "\n- - [", "[\\", "\n>"])
def test_text_that_almost_fits_is_read_in_a_time_that_grows_with_its_length(piece):
    """A megabyte of it: a pattern that tried again from each place would
    take hours."""
    began = time.process_time()
    list(find_links(piece * (1_000_000 // len(piece))))
    assert time.process_time() - began < 5


def test_a_rename_keeps_windows_line_ends(tcw, tmp_path):  # noqa: F811
    """In a description and in a record beside it, with a fence that the
    rename must still see as code."""
    root = described(tmp_path, "")
    text = ("[a](tcw://demo.taxonomy/desk)\r\n\r\n~~~\r\n[b](tcw://demo.taxonomy/desk)\r\n"
            "~~~\r\n\r\n[c](tcw://demo.taxonomy/desk\r\n\"t\")\r\n")
    (root / TERM).write_bytes(text.encode())
    record = root / "docs/taxonomy/till/tcw-taxonomy.yaml"
    before = record.read_bytes().replace(b"\n", b"\r\n") + \
        b"relates-to:\r\n- demo.taxonomy/desk\r\n"
    record.write_bytes(before)
    ran = tcw(["taxonomy", "rename", "desk", "table"], root)
    assert ran.code == 0, ran
    assert (root / TERM).read_bytes().decode() == \
        text.replace("[a](tcw://demo.taxonomy/desk", "[a](tcw://demo.taxonomy/table").replace(
            "[c](tcw://demo.taxonomy/desk", "[c](tcw://demo.taxonomy/table")
    assert record.read_bytes() == before.replace(b"/desk", b"/table")
