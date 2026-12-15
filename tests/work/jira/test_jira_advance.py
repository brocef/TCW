"""`advance`, `discard` and `path` in Jira mode, through the CLI (TCW-71 AC 10,
and AC 3's `advance` case). The qa rules are TCW-69's `advance`, unchanged."""

import pytest

from tcw.work.jira.mapping import document_text
from tests.fullids import wid
from tests.work.jira.conftest import JiraProject, jira_config
from tests.work.projects import make_project


def at(project, status, words="x"):
    return project.item("Item", words, status=status)


def newest_comment(project, key):
    return document_text(project.fake.tickets[key].comments[-1]["body"])


def accept_review(project, folder):
    path = project.work / folder / "review" / "round-1.md"
    path.parent.mkdir(parents=True)
    path.write_text("---\nverdict: accepted\njudges: 0\n---\n")


def test_a_bare_advance_from_qa_is_refused(jira_project, tcw):
    key, folder = at(jira_project, "In QA")
    result = tcw(["advance", folder], jira_project.root)
    assert result.code == 3, result.err
    assert jira_project.fake.writes() == []


def test_back_to_implement_from_qa_with_a_reason(jira_project, tcw):
    key, folder = at(jira_project, "In QA")
    result = tcw(["advance", folder, "--to", "implement", "--reason", "fails on iOS"],
                 jira_project.root)
    assert result.code == 0, result.err
    assert jira_project.fake.tickets[key].status == "In Progress"
    assert "fails on iOS" in newest_comment(jira_project, key)


def test_completed_from_qa_checks_only_reviews_verdict(jira_project, tcw):
    key, folder = at(jira_project, "In QA")
    refused = tcw(["advance", folder, "--to", "completed", "--reason", "QA passed"],
                  jira_project.root)
    assert refused.code == 3 and "review" in refused.err
    assert jira_project.fake.tickets[key].status == "In QA"
    accept_review(jira_project, folder)
    result = tcw(["advance", folder, "--to", "completed", "--reason", "QA passed"],
                 jira_project.root)
    assert result.code == 0, result.err
    assert jira_project.fake.tickets[key].status == "Done"
    assert not (jira_project.work / folder / "qa").exists()


def test_inbox_is_refused(jira_project, tcw):
    key, folder = at(jira_project, "Triage")
    result = tcw(["advance", folder, "--to", "inbox", "--force", "--reason", "back"],
                 jira_project.root)
    assert result.code == 3
    assert jira_project.fake.tickets[key].status == "Triage"


def test_discard_from_an_unmapped_status(jira_project, tcw):
    jira_project.fake.projects["TCW"].statuses += ("Backlog",)
    key, folder = at(jira_project, "Backlog")
    result = tcw(["discard", folder, "--reason", "not needed"], jira_project.root)
    assert result.code == 0, result.err
    assert jira_project.fake.tickets[key].status == "Won't Do"
    assert "not needed" in newest_comment(jira_project, key)


@pytest.mark.parametrize("stage", ["request", "qa"])
@pytest.mark.parametrize("handoff", [False, True])
def test_path_to_a_stage_jira_keeps_is_refused(jira_project, tcw, stage, handoff):
    _, folder = at(jira_project, "In Progress")
    result = tcw(["path", folder, stage, *(["--handoff"] if handoff else [])],
                 jira_project.root)
    assert result.code == 3
    assert "Jira" in result.err


def test_typing_a_key_to_advance(jira_project, tcw):
    key, folder = at(jira_project, "Triage")
    result = tcw(["advance", key], jira_project.root)
    assert result.code == 0, result.err
    assert jira_project.fake.tickets[key].status == "Specifying"
    assert jira_project.fake.writes() == [("POST", f"/rest/api/3/issue/{key}/transitions")]


NEXT = "next: before working the "


def next_lines(err: str) -> list[str]:
    return [line for line in err.splitlines() if line.startswith(NEXT)]


def test_a_move_names_the_next_stage_instructions(jira_project, tcw):
    key, folder = at(jira_project, "Specifying")
    result = tcw(["advance", folder], jira_project.root)
    assert result.code == 0, result.err
    assert result.out == "plan\n"
    item = wid(jira_project.id, folder)
    assert next_lines(result.err) == [
        f"next: before working the `plan` stage, load its instructions in full "
        f"with `tcw work stage prompt plan {item}` (where the TCW plugin is "
        f"installed, the `stage-prompt` skill)."]


def test_a_move_with_a_failed_post_hook_still_names_them(tmp_path, fake, tcw):
    config = jira_config()
    config["stages"]["plan"]["post"] = [{"command": "exit 1"}]
    project = JiraProject(make_project(tmp_path, "tcw", config=config), "tcw", fake)
    key, folder = at(project, "Specifying")
    result = tcw(["advance", folder], project.root)
    assert result.code == 6, result.err
    assert result.out == "plan\n"
    assert len(next_lines(result.err)) == 1
    assert f"`tcw work stage prompt plan {wid(project.id, folder)}`" in next_lines(
        result.err)[0]


def test_a_dry_run_names_nothing(jira_project, tcw):
    key, folder = at(jira_project, "Specifying")
    result = tcw(["advance", folder, "--dry-run"], jira_project.root)
    assert result.code == 0, result.err
    assert "would move" in result.err
    assert next_lines(result.err) == []


def test_a_refused_move_names_nothing(jira_project, tcw):
    key, folder = at(jira_project, "In QA")
    result = tcw(["advance", folder], jira_project.root)
    assert result.code == 3, result.err
    assert next_lines(result.err) == []


def test_a_move_to_completed_names_nothing(jira_project, tcw):
    key, folder = at(jira_project, "In QA")
    accept_review(jira_project, folder)
    result = tcw(["advance", folder, "--to", "completed", "--reason", "QA passed"],
                 jira_project.root)
    assert result.code == 0, result.err
    assert result.out == "completed\n"
    assert next_lines(result.err) == []


def test_an_error_names_nothing(jira_project, tcw, monkeypatch):
    """The backend reported a stage other than the one asked for."""
    from tcw import exit as codes
    from tcw.work import cli as work_cli
    from tcw.work.advance import Outcome
    key, folder = at(jira_project, "Specifying")
    monkeypatch.setattr(work_cli, "advance_item", lambda *a, **k: Outcome(
        codes.ERROR, "spec", ("asked the backend to move it, but it reports spec",)))
    result = tcw(["advance", folder], jira_project.root)
    assert result.code == codes.ERROR
    assert next_lines(result.err) == []
