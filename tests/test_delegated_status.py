"""The status `Delegated`: declared here, set by each project that inherits it
(TCW-188)."""

from __future__ import annotations

import pytest

from tcw.errors import UsageError
from tests.projectfiles import write_config, write_manifest
from tests.test_capabilities_federation import repo, store, write_cap
from tests.test_project_files_cli import tcw

PATH = "accounts/stay"


def child_of(tmp_path, name, *parents):
    root = repo(tmp_path, name)
    write_config(root, f"id: {name}\nparents:\n" + "".join(
        f"- id: {p.name}\n  inherit: [capabilities]\n" for p in parents))
    write_manifest(root, {p.name: f"../{p.name}" for p in parents})
    return root


@pytest.fixture
def pair(tmp_path):
    base = repo(tmp_path, "base")
    write_cap(base, PATH, Status="Delegated")
    write_cap(base, "other/thing", Status="Missing")
    return base, child_of(tmp_path, "app", base)


def told(root, identifier=None) -> list[str]:
    return [f.message for f in store(root).check(identifier=identifier)
            if f.severity == "warning"]


def test_the_status_is_taken_and_filtered(pair):
    base, _ = pair
    done = tcw(base, "capabilities", "add", "accounts/leave", "Leave", "--status",
               "Delegated")
    assert done.code == 0, done
    assert tcw(base, "capabilities", "set", "other/thing", "--status", "Delegated").code == 0
    done = tcw(base, "capabilities", "list", "--status", "Delegated")
    assert done.out.split() == [f"base.capabilities/{p}" for p in
                                ("accounts/leave", PATH, "other/thing")]


def test_a_project_that_set_none_is_told(pair):
    base, app = pair
    assert told(base) == []
    [message] = told(app)
    assert message.startswith("its status is Delegated by 'base', and 'app' has not set "
                              f"its own: set one with tcw capabilities set {PATH} ")
    done = tcw(app, "validate")
    assert done.code == 0 and f"base.capabilities/{PATH}: {message}" in done.err + done.out
    # A record of its own that sets no status is no answer either.
    write_cap(app, PATH, complete=False, Priority="P1")
    assert told(app) == [message]
    [finding] = [f for f in store(app).check() if f.severity == "warning"]
    assert finding.where == f"docs/capabilities/{PATH}/tcw-capability.yaml"
    write_cap(app, PATH, complete=False, Status="Supported")
    assert told(app) == []


def test_a_broken_record_hides_no_other_warning(pair):
    _, app = pair
    write_cap(app, "other/thing", complete=False, Status="Omitted")
    [state] = (app / "docs/capabilities/other/thing").glob("*.yaml")
    state.write_text("tcw-version: 99.0.0\nStatus: Omitted\n")
    assert len(told(app)) == 1


def test_a_project_in_the_middle_passes_it_on(pair, tmp_path):
    base, app = pair
    low = child_of(tmp_path, "low", app)
    assert ["by 'base'" in m for m in told(low)] == [True]
    write_cap(app, PATH, complete=False, Status="Delegated")
    assert told(app) == []
    assert ["by 'app'" in m for m in told(low)] == [True]


@pytest.mark.parametrize("field,value", [("Gaps", "no phone"), ("Blocked by", "other/thing")])
def test_gaps_and_blockers_do_not_belong(pair, field, value):
    base, app = pair
    with pytest.raises(UsageError, match=f"Delegated takes no {field}.*nothing was written"):
        store(base).add("a/b", "B", status="Delegated", fields={field: value})
    assert not (base / "docs/capabilities/a").exists()
    # Inherited: the project that wrote Delegated has to clear it.
    write_cap(base, "a/part", Status="Partial" if field == "Gaps" else "Blocked",
              **{field: value})
    write_cap(app, "a/part", complete=False, Status="Delegated")
    errors = [f.message for f in store(app).check() if f.severity == "error"]
    assert errors == [f"Delegated takes no {field}, since nothing is delivered here; "
                      f"clear it with --field '{field}='"]
    store(app).set("a/part", {field: None})
    assert [f for f in store(app).check() if f.severity == "error"] == []


def test_drift_lists_it_until_ruled_on(pair):
    _, app = pair
    listed = [c.path for c in store(app).unreviewed_inherited()]
    assert PATH in listed
    store(app).set(PATH, {"Status": "Delegated"})
    assert PATH not in [c.path for c in store(app).unreviewed_inherited()]


def test_one_capability_by_name(pair):
    _, app = pair
    assert len(told(app, PATH)) == 1
    assert told(app, "other/thing") == []


def test_a_status_only_cleared_is_not_set(pair):
    _, app = pair
    store(app).set(PATH, {"Status": None})
    [message] = told(app)
    assert "by 'base'" in message
    store(app).set("other/thing", {"Status": None})
    assert len(told(app)) == 1, "nothing was delegated there"
