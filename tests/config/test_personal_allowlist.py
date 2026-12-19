"""What a personal file may set (TCW-72 AC 6, 7, 15, 18, and Design 4.6)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tcw.config import PERSONAL_KEYS, load_config
from tests.config.conftest import problem_lines
from tests.work.jira.conftest import jira_config


def nested(dotted: str, value) -> dict:
    """`a.b.c: v` as `{a: {b: {c: v}}}`."""
    out = value
    for key in reversed(dotted.split(".")):
        out = {key: out}
    return out


SHARED = [
    ("id", "other"),
    ("work.backend", "jira"),
    ("work.path", "elsewhere"),
    ("work.tags", ["a"]),
    ("work.documentation", []),
    ("work.hooks.timeout", 5),
    ("work.hooks.output-cap", 10),
    ("work.stages.spec.enabled", False),
    ("work.stages.spec.pre", [{"command": "true"}]),
    ("work.stages.spec.status", "Doing"),
    ("taxonomy.extends", ["up"]),
    ("capabilities.extends", ["up"]),
    ("projects.x.path", "../x"),
    ("projects.x.jira.credentials.email-env", "MINE"),
    ("work.jira.site", "https://example.atlassian.net"),
    ("work.jira.timeout", 3),
    ("display", "compact"),
]


@pytest.mark.parametrize("key, value", SHARED, ids=[k for k, _ in SHARED])
def test_a_shared_key_in_a_personal_file_is_one_problem(personal, key, value):
    personal.local(nested(key, value))
    config = load_config(personal.root)
    lines = problem_lines(config)
    assert len(lines) == 1, lines
    assert lines[0].startswith(f".tcw/tcw-config.local.yaml: {key}: "), lines
    assert [s.key_path for s in config.refused] == [tuple(key.split("."))]


def test_a_refused_value_is_not_merged(personal):
    personal.local({"id": "other"})
    assert load_config(personal.root).values["id"] == "p"


def test_the_stages_mapping_must_be_a_mapping(personal):
    personal.local({"work": {"stages": ["a"]}})
    lines = problem_lines(load_config(personal.root))
    assert lines == [".tcw/tcw-config.local.yaml: work.stages: must be a mapping"]


def test_the_overridable_keys_are_accepted(personal):
    personal.local({"user": {"name": "Brian"},
                    "work": {"stages": {"spec": {"prompt": [{"blob": "x"}],
                                                 "post": [{"command": "true"}]}},
                             "procedures": {"audit-backlog": [{"blob": "y"}]}}})
    assert problem_lines(load_config(personal.root)) == []


def test_credential_names_are_accepted_in_a_jira_mode_project(personal):
    personal.project({"work": jira_config("p")})
    personal.local(nested("work.jira.credentials", {"email-env": "MY_EMAIL",
                                                     "token-env": "MY_TOKEN"}))
    config = load_config(personal.root)
    assert problem_lines(config) == []
    assert (config.jira.email_env, config.jira.token_env) == ("MY_EMAIL", "MY_TOKEN")
    assert config.values["work"]["jira"]["site"] == jira_config("p")["jira"]["site"]


def test_credential_names_are_skipped_outside_jira_mode(personal):
    personal.user(nested("work.jira.credentials.email-env", "MY_EMAIL"))
    config = load_config(personal.root)
    assert config.problems == []
    assert "jira" not in config.values["work"]
    assert [(s.key_path, s.value) for s in config.skipped] == \
        [(("work", "jira", "credentials", "email-env"), "MY_EMAIL")]


def test_a_credential_name_that_is_not_a_name_is_reported_without_its_value(personal):
    personal.project({"work": jira_config("p")})
    personal.local(nested("work.jira.credentials.token-env", "abc def/123"))
    lines = problem_lines(load_config(personal.root))
    assert len(lines) == 1, lines
    assert lines[0].startswith(
        ".tcw/tcw-config.local.yaml: work.jira.credentials.token-env: ")
    assert "abc def/123" not in lines[0]


def test_user_in_the_project_file_is_a_problem(personal):
    personal.project({"user": {"name": "a"}})
    config = load_config(personal.root)
    lines = problem_lines(config)
    assert len(lines) == 1 and lines[0].startswith(".tcw/tcw-config.yaml: user: ")
    assert ".tcw/tcw-config.local.yaml" in lines[0]
    assert Path(personal.user_file).as_posix() in lines[0]
    assert config.user_name is None


@pytest.mark.parametrize("user, words", [
    ({"name": " a"}, "user.name"),
    ({"name": ""}, "user.name"),
    ({"name": 5}, "user.name"),
    ({"email": "a"}, "user.email"),
])
def test_a_bad_user_entry_is_a_problem(personal, user, words):
    personal.local({"user": user})
    lines = problem_lines(load_config(personal.root))
    assert len(lines) == 1 and words in lines[0], lines


@pytest.mark.parametrize("mapping", [
    {"user": None},
    {"user": {"name": None}},
    {"work": None},
    {"work": {"stages": {"spec": {"prompt": None}}}},
])
def test_null_in_a_personal_file_is_a_problem(personal, mapping):
    personal.local(mapping)
    lines = problem_lines(load_config(personal.root))
    assert len(lines) == 1 and "null" in lines[0], lines


def test_the_allowlist_is_importable_and_exact():
    assert PERSONAL_KEYS == (
        "user.name",
        "work.stages.*.prompt",
        "work.stages.*.post",
        "work.procedures.*",
        "capabilities.procedures.*",
        "taxonomy.procedures.*",
        "work.jira.credentials.email-env",
        "work.jira.credentials.token-env",
    )
    assert isinstance(PERSONAL_KEYS, tuple)


# -- What a missing credential is told to correct (TCW-149) -------------------

def _missing(root: Path) -> str:
    from tcw.work.jira.client import JiraClient, TrackerAuthError
    config = load_config(root)
    assert problem_lines(config) == []
    with pytest.raises(TrackerAuthError) as error:
        JiraClient(config.jira).myself()
    return str(error.value).split("Export them, or correct ", 1)[1]


def test_the_place_that_set_a_credentials_name_is_named(personal, monkeypatch):
    for name in ("TCW_TEST_JIRA_EMAIL", "TCW_TEST_JIRA_TOKEN", "MY_EMAIL", "MY_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    personal.project({"work": jira_config("p")})
    shared, local = ".tcw/tcw-config.yaml", ".tcw/tcw-config.local.yaml"
    key = "work.jira.credentials"
    assert _missing(personal.root) == f"{key} in {shared}."
    personal.local(nested(f"{key}.token-env", "MY_TOKEN"))
    assert _missing(personal.root) == \
        f"{key}.email-env in {shared} and {key}.token-env in {local}."
    # Only the one without a value.
    monkeypatch.setenv("TCW_TEST_JIRA_EMAIL", "a@example.invalid")
    assert _missing(personal.root) == f"{key} in {local}."
    monkeypatch.delenv("TCW_TEST_JIRA_EMAIL")
    personal.local_file.unlink()
    personal.user(nested(key, {"email-env": "MY_EMAIL", "token-env": "MY_TOKEN"}))
    user = personal.user_file.as_posix()
    assert _missing(personal.root) == f"{key} in {user}."
    monkeypatch.setenv("TCW_WORK_JIRA_CREDENTIALS_EMAIL_ENV__P", "OTHER_EMAIL")
    assert _missing(personal.root) == (
        f"TCW_WORK_JIRA_CREDENTIALS_EMAIL_ENV__P (which sets {key}.email-env) and "
        f"{key}.token-env in {user}.")


def test_a_parents_file_that_set_a_credentials_name_is_named(tmp_path, monkeypatch):
    from tests.projectfiles import write_config, write_manifest
    for name in ("TCW_TEST_JIRA_EMAIL", "TCW_TEST_JIRA_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    import yaml
    config = jira_config("base")
    own = {"backend": "jira", "stages": config["stages"]}
    base, app = tmp_path / "base", tmp_path / "app"
    for root in (base, app):
        root.mkdir()
    write_config(base, yaml.safe_dump({"id": "base", "work": config}))
    write_config(app, yaml.safe_dump({"id": "app", "parents": ["base"], "work": own}))
    write_manifest(app, {"base": "../base"})
    assert _missing(app) == \
        f"work.jira.credentials in {(base / '.tcw' / 'tcw-config.yaml').resolve().as_posix()}."
