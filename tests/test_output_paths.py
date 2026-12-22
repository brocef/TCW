"""The folder `shown` gives paths from (TCW-135): the current one, or the one
`showing_from` names for this thread."""

from __future__ import annotations

import threading

import pytest

from tcw.output import path_text, shown, showing_from


@pytest.fixture
def inside(tmp_path, monkeypatch):
    (tmp_path / "app/src").mkdir(parents=True)
    monkeypatch.chdir(tmp_path / "app/src")
    return tmp_path / "app"


def test_paths_are_shown_from_the_named_folder(inside, tmp_path):
    file = inside / "docs/work/x.yaml"
    assert shown(file) == path_text(file)          # outside the current folder
    with showing_from(inside):
        assert shown(file) == "docs/work/x.yaml"
        assert shown(tmp_path / "board/x.yaml") == path_text(tmp_path / "board/x.yaml")
    assert shown(file) == path_text(file)
    assert shown(inside / "src/a.py") == "a.py"


def test_a_relative_path_is_still_one_from_the_current_folder(inside):
    with showing_from(inside):
        assert shown("a.py") == "src/a.py"


def test_the_folder_before_is_put_back_after_a_failure(inside, tmp_path):
    with showing_from(tmp_path):
        with pytest.raises(RuntimeError):
            with showing_from(inside):
                raise RuntimeError
        assert shown(inside / "x") == "app/x"
    assert shown(inside / "x") == path_text(inside / "x")


def test_each_thread_has_its_own(tmp_path):
    both, seen = threading.Barrier(2, timeout=30), {}

    def answer(name: str) -> None:
        with showing_from(tmp_path / name):
            both.wait()
            seen[name] = shown(tmp_path / name / "docs/x")
            both.wait()
    threads = [threading.Thread(target=answer, args=(name,)) for name in ("a", "b")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert seen == {"a": "docs/x", "b": "docs/x"}
