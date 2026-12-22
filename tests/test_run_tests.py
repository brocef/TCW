"""`scripts/run_tests.py` runs every test once and reports each failure
(TCW-84). Each test gives it a small suite of its own."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from scripts import run_tests


@pytest.fixture
def suite(tmp_path, monkeypatch):
    """A repository of two test files; its root, and the folder that
    temporary folders are made in."""
    (tmp_path / "tests/deep").mkdir(parents=True)
    (tmp_path / "temp").mkdir()
    (tmp_path / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    (tmp_path / "tests/test_one.py").write_text(
        "import pytest\n\ndef test_a():\n    pass\n\ndef test_b():\n    pytest.skip('no')\n",
        encoding="utf-8")
    (tmp_path / "tests/deep/test_two.py").write_text(
        "import pytest\n\n@pytest.mark.xfail\ndef test_c():\n    assert False\n\n"
        "@pytest.mark.parametrize('n', [1, 2])\ndef test_d(n, tmp_path):\n    pass\n",
        encoding="utf-8")
    monkeypatch.setattr(run_tests, "ROOT", tmp_path)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "temp"))
    return tmp_path


def left(suite: Path) -> list[Path]:
    return list((suite / "temp").iterdir())


@pytest.mark.parametrize("jobs", ["1", "3"])
def test_every_test_is_run_and_counted(suite, capsys, jobs):
    assert run_tests.main(["-j", jobs]) == 0
    said = capsys.readouterr().out.splitlines()
    assert len(said) == 1
    for part in ("3 passed", "1 skipped", "1 xfailed", "in 2 parts", f"{jobs} at a time"):
        assert part in said[0]
    assert left(suite) == []


def test_a_failure_is_printed_and_its_folder_kept(suite, capsys):
    (suite / "tests/test_three.py").write_text(
        "def test_e(tmp_path):\n    assert 1 == 2\n", encoding="utf-8")
    assert run_tests.main([]) == 1
    said = capsys.readouterr().out
    assert "assert 1 == 2" in said and "FAILED tests/test_three.py::test_e" in said
    assert "run_tests: exit code 1 from: pytest tests/test_three.py" in said
    [kept] = left(suite)
    assert str(kept.resolve()) in said and list(kept.rglob("test_e*"))


def test_a_file_that_cannot_be_imported_fails_the_run(suite, capsys):
    (suite / "tests/test_three.py").write_text("import no_such_module\n", encoding="utf-8")
    assert run_tests.main([]) == 1
    assert "No module named 'no_such_module'" in capsys.readouterr().out


def test_a_test_that_reports_no_result_fails_the_run(suite, capsys, monkeypatch):
    groups = run_tests.groups
    monkeypatch.setattr(run_tests, "groups", lambda files, most: groups(files, most)[1:])
    assert run_tests.main([]) == 1
    assert "run_tests: 5 tests were collected and 2 reported a result" in capsys.readouterr().out


def test_a_file_without_tests_is_no_failure(suite):
    (suite / "tests/test_none.py").write_text("", encoding="utf-8")
    assert run_tests.main([]) == 0


def test_only_the_paths_given_are_run(suite, capsys):
    assert run_tests.main(["tests/deep", "tests/deep/test_two.py"]) == 0
    assert "2 passed, 1 xfailed" in capsys.readouterr().out
    for path in ("tests/test_gone.py", ".."):
        with pytest.raises(SystemExit, match=f"there is no {path} in this repository"):
            run_tests.main([path])


def test_a_run_that_counts_no_test_fails(suite, capsys, monkeypatch):
    """With another `-q`, pytest prints neither its counts nor its list."""
    monkeypatch.setenv("PYTEST_ADDOPTS", "-q")
    assert run_tests.main([]) == 1
    assert "0 tests were collected" in capsys.readouterr().out


def test_the_repository_is_not_on_the_module_search_path(suite):
    """It is under `python -m pytest`, which hides a missing `pythonpath`."""
    (suite / "beside.py").write_text("", encoding="utf-8")
    (suite / "tests/test_three.py").write_text("def test_e():\n    import beside\n",
                                               encoding="utf-8")
    assert run_tests.main([]) == 1


@pytest.mark.parametrize("most", [1, 2, 7, 1000])
def test_each_file_is_in_one_group(suite, most):
    for n in range(20):
        (suite / f"tests/test_size_{n}.py").write_text("#" * (n * n * 10), encoding="utf-8")
    files = run_tests.files_under(["tests"])
    made = run_tests.groups(files, most)
    assert sorted(f for group in made for f in group) == sorted(files)
    assert len(files) == 22 and all(made)


def test_ci_runs_this_script():
    workflow = Path(run_tests.__file__).parents[1] / ".github/workflows/test.yml"
    assert "- run: python scripts/run_tests.py --share $" in workflow.read_text(encoding="utf-8")


def test_the_shares_hold_every_file_once(suite, capsys):
    for n in range(5):
        (suite / f"tests/test_more{n}.py").write_text("#" * n + "\ndef test_x():\n    pass\n",
                                                      encoding="utf-8")
    files = run_tests.files_under(["tests"])
    for n in (1, 2, 3, 9):
        shares = [run_tests.share_of(files, (k, n)) for k in range(1, n + 1)]
        assert sorted(file for share in shares for file in share) == sorted(files)
        assert max(map(len, shares)) - min(map(len, shares)) <= 1
    ran = 0
    for share in ("1/2", "2/2"):
        assert run_tests.main(["--share", share]) == 0
        ran += run_tests.counts(capsys.readouterr().out)["passed"]
    assert ran == 3 + 5


@pytest.mark.parametrize("share", ["0/2", "3/2", "2", "1/0", "a/b"])
def test_a_share_that_is_none_is_refused(suite, capsys, share):
    with pytest.raises(SystemExit) as stopped:
        run_tests.main(["--share", share])
    assert stopped.value.code == 2 and "is not a share" in capsys.readouterr().err


def test_ci_runs_every_share():
    """Each system and Python version in the workflow has all its shares."""
    import yaml
    text = (Path(__file__).parent.parent / ".github/workflows/test.yml").read_text(
        encoding="utf-8")
    held: dict[tuple, list[str]] = {}
    for job in yaml.safe_load(text)["jobs"]["pytest"]["strategy"]["matrix"]["include"]:
        held.setdefault((job["os"], job["python-version"]), []).append(job["share"])
    for shares in held.values():
        of = len(shares)
        assert sorted(shares) == [f"{k}/{of}" for k in range(1, of + 1)], held


def test_a_failure_is_named_on_a_console_that_lacks_a_character(suite, monkeypatch):
    import io
    (suite / "tests/test_three.py").write_text(
        "def test_e():\n    assert '\\ufffd\\u2192' == ''\n", encoding="utf-8")
    held = io.BytesIO()
    monkeypatch.setattr("sys.stdout", io.TextIOWrapper(held, encoding="cp1252"))
    assert run_tests.main([]) == 1
    run_tests.sys.stdout.flush()
    said = held.getvalue().decode("cp1252")
    assert "FAILED tests/test_three.py::test_e" in said and "1 failed" in said, said
