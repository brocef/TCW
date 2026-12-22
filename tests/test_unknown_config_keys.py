"""`tcw validate` warns about a configuration key TCW does not know (TCW-146)."""

from __future__ import annotations

import pytest

from tcw.config_keys import known_keys, unknown_keys
from tests.projectfiles import write_config
from tests.test_project_files_cli import tcw
from tests.work.projects import make_project


@pytest.fixture
def app(tmp_path):
    return make_project(tmp_path, "app")


def about(done) -> list[str]:
    return [line for line in (done.out + done.err).splitlines()
            if "does not know this key" in line]


def test_an_unknown_key_is_a_warning(app):
    write_config(app, "id: app\ntaxonmy:\n  path: x\nzebra: 1\n")
    done = tcw(app, "validate")
    assert done.code == 0, done
    first, second = about(done)
    assert first == ("warning: .tcw/tcw-config.yaml: taxonmy: TCW does not know this key, "
                     "so it is ignored; did you mean 'taxonomy'?")
    assert "zebra: " in second and "the known ones are capabilities, children, id" in second
    assert "user" not in second, "an error in a shared file, so not one to offer"


def test_the_personal_file_keeps_its_error(app):
    write_config(app, "id: app\n")
    shared = (app / ".tcw/tcw-config.yaml").read_text()
    version = shared.splitlines()[0]
    (app / ".tcw/tcw-config.local.yaml").write_text(f"{version}\ntaxonmy: 1\n")
    done = tcw(app, "validate", env={"TCW_NO_PERSONAL_CONFIG": None})
    assert done.code == 1, done
    assert about(done) == []
    assert (done.out + done.err).count("taxonmy") == 1


def test_a_key_of_a_section():
    found = unknown_keys({"taxonomy": {"pth": "x", "path": "y"},
                          "capabilities": {"path": "z", "zebra": 1}, "work": {"zebra": 1}})
    assert [path for path, _ in found] == [("taxonomy", "pth"), ("capabilities", "zebra")]
    assert "did you mean 'path'?" in found[0][1]


def test_every_known_key_is_silent():
    mapping: dict = {"tcw-version": "4.4.2"}
    for path in known_keys():
        at = mapping
        for part in path[:-1]:
            at = at.setdefault(part, {})
        at.setdefault(path[-1], {})
    assert unknown_keys(mapping) == []


def test_a_key_with_an_error_gets_no_warning(app):
    assert unknown_keys({"Bad_Key": 1, 3: 1, "projects": {}, "connected-projects": {},
                         "user": {"name": "a"}, "taxonomy": {"extends": ["x"]},
                         "capabilities": {"extends": ["x"]}}) == []


def test_no_other_command_says_it(app):
    write_config(app, "id: app\nzebra: 1\n")
    done = tcw(app, "work", "list")
    assert done.code == 0, done
    assert "zebra" not in done.out + done.err
