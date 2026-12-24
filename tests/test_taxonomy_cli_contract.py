"""`tcw taxonomy` on the output contract (TCW-73 Design 1, 2, 4, 8; AC 2, 8,
9, 10).

stdout carries the product, stderr names every file changed, and each failure
exits with its class's code.
"""

import io
import json
import sys

import pytest

from tcw.cli import main
from tcw.store.fs import init
from tests.work.projects import make_project
from tests.statefiles import write_state, TAXONOMY_STATE



@pytest.fixture
def project(tmp_path):
    root = make_project(tmp_path, "fx")
    init(["taxonomy"], root, "fx")
    return root


@pytest.fixture
def run(monkeypatch, capsys):
    def run(root, *argv, stdin=""):
        monkeypatch.chdir(root)
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
        try:
            code = main(list(argv))
        except SystemExit as stop:
            code = stop.code
        captured = capsys.readouterr()
        return code, captured.out, captured.err
    return run


def test_a_mistyped_command_is_a_usage_error_not_a_lookup(project, run):
    code, out, err = run(project, "taxonomy", "lst")
    assert (code, out) == (2, "")
    assert "list" in err and "no such term" not in err


def test_add_prints_the_path_and_names_its_files(project, run):
    code, out, err = run(project, "taxonomy", "add", "Widget", stdin="A small part.\n")
    assert (code, out) == (0, "fx.taxonomy/widget\n")
    assert err.splitlines() == ["wrote docs/taxonomy/widget/tcw-taxonomy.yaml",
                                "wrote docs/taxonomy/widget/description.md"]
    assert run(project, "taxonomy", "add", "Widget")[0] == 3


def test_show_of_nothing_is_not_found(project, run):
    code, out, err = run(project, "taxonomy", "show", "nosuch")
    assert (code, out) == (4, "")
    assert err.startswith("tcw taxonomy show: ")


def test_rm_of_a_referenced_term_is_refused(project, run):
    run(project, "taxonomy", "add", "Invoice")
    run(project, "taxonomy", "add", "Payment")
    meta = project / "docs" / "taxonomy" / "payment" / TAXONOMY_STATE
    write_state(meta, meta.read_text().replace("relatesTo: []", "relatesTo: [fx.taxonomy/invoice]"))
    code, out, err = run(project, "taxonomy", "rm", "invoice")
    assert (code, out) == (3, "")
    assert "payment" in err


def test_rm_names_each_file_it_removed(project, run):
    run(project, "taxonomy", "add", "Widget")
    code, out, err = run(project, "taxonomy", "rm", "widget")
    assert (code, out) == (0, "")
    assert sorted(err.splitlines()) == ["removed docs/taxonomy/widget/description.md",
                                        "removed docs/taxonomy/widget/tcw-taxonomy.yaml"]


def test_list_and_search_print_one_path_per_line(project, run):
    run(project, "taxonomy", "add", "Widget", stdin="small\n")
    run(project, "taxonomy", "add", "Gear", "--parent", "widget")
    assert run(project, "taxonomy", "list")[1] == \
        "fx.taxonomy/widget\nfx.taxonomy/widget/gear\n"
    assert run(project, "taxonomy", "search", "small")[1] == "fx.taxonomy/widget\n"
    data = json.loads(run(project, "taxonomy", "list", "--json")[1])
    assert data["schema"] == 2
    assert data["terms"][1] == {"full-id": "fx.taxonomy/widget/gear", "owner": "fx",
                                "parent": "fx.taxonomy/widget",
                                "name": "Gear", "kind": "Vocabulary",
                                "labels": {}, "overrides": None,
                                "vocabulary": [], "relatesTo": []}
    assert data["terms"][0]["parent"] is None


def test_list_and_search_give_each_terms_links_as_show_does(project, run):
    run(project, "taxonomy", "add", "Invoice", stdin="A bill.\n")
    run(project, "taxonomy", "add", "Payment", stdin="Pays a bill.\n")
    run(project, "taxonomy", "add", "Billing", "--kind", "feature",
        "--vocab", "invoice", stdin="Sends a bill.\n")
    meta = project / "docs" / "taxonomy" / "payment" / TAXONOMY_STATE
    write_state(meta, meta.read_text().replace("relatesTo: []",
                                               "relatesTo: [fx.taxonomy/invoice]"))
    links = {"fx.taxonomy/billing": (["fx.taxonomy/invoice"], []),
             "fx.taxonomy/invoice": ([], []),
             "fx.taxonomy/payment": ([], ["fx.taxonomy/invoice"])}
    for command in (["list"], ["search", "bill"]):
        code, out, err = run(project, "taxonomy", *command, "--json")
        assert code == 0, err
        terms = json.loads(out)["terms"]
        assert {t["full-id"]: (t["vocabulary"], t["relatesTo"]) for t in terms} == links
        for term in terms:
            shown = json.loads(run(project, "taxonomy", "show", term["full-id"],
                                   "--json")[1])["term"]
            assert list(shown.items())[:len(term)] == list(term.items())
        assert run(project, "taxonomy", *command)[1].splitlines() == list(links)


def test_show_json(project, run):
    run(project, "taxonomy", "add", "Widget", stdin="small\n")
    data = json.loads(run(project, "taxonomy", "show", "widget", "--json")[1])
    assert data["schema"] == 2 and data["term"]["full-id"] == "fx.taxonomy/widget"
    assert data["term"]["description"].strip() == "small"


@pytest.mark.parametrize("argv", [["taxonomy", "widget"], ["taxonomy", "init"],
                                  ["taxonomy", "check"],
                                  ["taxonomy", "add", "X", "a description"],
                                  ["taxonomy", "add", "X", "-s", "x"]])
def test_removed_spellings(project, run, argv):
    assert run(project, *argv)[0] == 2


@pytest.mark.parametrize("axis", ["taxonomy", "capabilities"])
@pytest.mark.parametrize("verb", ["add", "rm"])
def test_the_extends_commands_are_gone(tmp_path, run, axis, verb):
    """TCW 4.0 removes `tcw <axis> extends add|rm`: a project inherits from its
    parents (TCW-112 Design 1). Naming one is a usage error (2) that names
    nothing it wrote."""
    project = make_project(tmp_path, "fx")
    init([axis], project, "fx")
    code, out, err = run(project, axis, "extends", verb, "base")
    assert (code, out) == (2, ""), err
    assert "invalid choice: 'extends'" in err, err
