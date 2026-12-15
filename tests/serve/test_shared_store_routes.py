"""The web app refuses a write to a store that shares a folder with another
store of the family, 409 `refused`, before the route's handler runs
(TCW-154 Design 4, AC 11, 20). The fixtures are the CLI tests' `par` and
`chi`, served from `chi`."""

from __future__ import annotations

import yaml

from tests.projectfiles import config_file, write_config_file
from tests.serve.test_records import assert_error
from tests.test_shared_store_writes import (SHARED, f_caps, f_work, snapshot,  # noqa: F401
                                            tcw)


def _revision(served, path: str) -> str:
    answer = served.get(path)
    assert answer.status == 200, answer.body
    return answer.json["coreRevision"]


def _refused(answer, store: str) -> None:
    assert_error(answer, 409, "refused")
    error = answer.json["error"]
    assert error.startswith(f"the {store} store of project 'chi' ("), error
    assert SHARED in error and "nothing was changed" in error
    assert "in the configuration of project 'chi'" in error


def test_ac11_capability_writes_are_refused(f_caps, serve_project):
    par, chi, _ = f_caps
    served = serve_project(chi)
    revision = _revision(served, "/api/capabilities/keep-me")
    before = snapshot(par, chi)
    _refused(served.post("/api/capabilities", {"path": "do-thing", "name": "Do thing"}),
             "capabilities")
    _refused(served.patch("/api/capabilities/keep-me",
                          {"revision": revision, "fields": {"Status": "Supported"}}),
             "capabilities")
    assert snapshot(par, chi) == before


def test_ac11_reads_answer_as_without_the_check(f_caps, serve_project, monkeypatch):
    _, chi, _ = f_caps
    served = serve_project(chi)
    paths = ["/api/capabilities", "/api/capabilities/keep-me", "/api/work"]
    checked = [served.get(p) for p in paths]
    monkeypatch.setattr("tcw.serve.server.refuse_shared_store", lambda *a, **k: None)
    unchecked = [served.get(p) for p in paths]
    assert all(a.status == 200 for a in checked), [a.body for a in checked]
    assert [(a.status, a.body) for a in checked] == [(a.status, a.body) for a in unchecked]


def test_ac11_work_writes_are_refused(f_work, serve_project):
    par, chi, item = f_work
    served = serve_project(chi)
    before = snapshot(par, chi)
    for method, path, body in [
        ("POST", "/api/work", {"title": "x"}),
        ("PATCH", f"/api/work/{item}", {"changes": {"priority": "low"},
                                        "expected": {"priority": "medium"}}),
        ("POST", f"/api/work/{item}/comments", {"text": "hi"}),
        ("PUT", f"/api/work/{item}/files/request/request.md",
         {"content": "x", "revision": None}),
        ("POST", f"/api/work/{item}/files", {"stage": "spec", "kind": "document"}),
        ("PUT", f"/api/work/{item}/declaration", {"revision": None, "capabilities": {},
                                                  "taxonomy": {}}),
    ]:
        _refused(served.request(method, path, body), "work")
    assert snapshot(par, chi) == before


def test_ac20_a_configuration_fixed_while_serving_lets_the_next_write_through(
        f_caps, serve_project):
    par, chi, _ = f_caps
    served = serve_project(chi)
    body = {"path": "do-thing", "name": "Do thing"}
    _refused(served.post("/api/capabilities", body), "capabilities")
    path = config_file(chi)
    document = yaml.safe_load(path.read_text())
    del document["capabilities"]
    write_config_file(path, yaml.safe_dump(document, sort_keys=False))
    answer = served.post("/api/capabilities", body)
    assert answer.status in (200, 201), answer.body
    assert (chi / "docs" / "capabilities" / "do-thing").is_dir()
    assert not (par / "docs" / "capabilities" / "do-thing").exists()
