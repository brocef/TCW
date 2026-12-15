"""TCW-154 review round 1: the store-layer check (`require_clear`) also guards
the two Jira writes the dispatcher's check would otherwise be the only guard
of — moving a ticket (`set_stage`, used by advance and discard) and adopting a
ticket, refused before its first edit. The dispatcher's own check passes in
these tests (the project shares no folder), and the store layer's is made to
refuse, as it would after a command declared the wrong stores."""

from __future__ import annotations

import pytest

from tcw.errors import Refused
from tests.work.jira.fake import FIELDS


@pytest.fixture
def refusing(monkeypatch):
    calls = []

    def refuse(root, store, **kw):
        calls.append(store)
        raise Refused("the item folders share a folder with another store")

    monkeypatch.setattr("tcw.work.jira.backend.require_clear", refuse)
    return calls


def test_a_ticket_move_meets_the_store_layer_check(tcw, jira_project, refusing):
    key, folder = jira_project.item(status="Triage")
    result = tcw(["advance", folder, "--to", "spec", "--force",
                  "--reason", "check"], jira_project.root)
    assert result.code == 3, result.err
    assert refusing == ["work"]
    assert jira_project.fake.tickets[key].status == "Triage"


def test_an_adoption_is_refused_before_the_ticket_is_edited(tcw, jira_project,
                                                             refusing):
    ticket = jira_project.fake.ticket("Adopt me", project="TCW", status="Triage")
    result = tcw(["tickets", "adopt", ticket.key], jira_project.root)
    assert result.code == 3, result.err
    assert refusing and set(refusing) == {"work"}
    assert FIELDS["TCW Item"] not in ticket.custom
    assert FIELDS["TCW Project"] not in ticket.custom
    assert not list(jira_project.work.glob(f"{ticket.key}-*"))
