"""Labels through the web server (TCW-179 plan step 9): the records answer
`labels` as the CLI's JSON does, a new term takes labels, and an edit sets
and clears them in the one write its revision check guards. "AC n" is the
spec's acceptance criterion n."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from tcw.store.fs import FsTaxonomyStore
from tests.test_taxonomy_labels import flat_family, term_file, write_term


def state_of(path: Path) -> dict:
    data = yaml.safe_load(path.read_text())
    data.pop("tcw-version", None)
    return data


def cli_json(tcw, root: Path, *argv) -> dict:
    result = tcw(["taxonomy", *argv, "--json"], root)
    assert result.code == 0, result.err
    return json.loads(result.out)


def test_ac17_the_server_answers_the_labels_the_cli_prints(tmp_path, serve_project, tcw):
    core, demo = flat_family(tmp_path)
    served = serve_project(core)
    for scope in ("own", "down"):
        listed = served.get(f"/api/taxonomy?scope={scope}").json["terms"]
        printed = cli_json(tcw, core, "list", "--scope", scope)["terms"]
        assert [(t["full-id"], t["labels"], t.get("labels-by-project")) for t in listed] \
            == [(t["full-id"], t["labels"], t.get("labels-by-project")) for t in printed]
    one = served.get("/api/taxonomy/shared?scope=down").json["term"]
    assert one["labels"] == {"audience": "public", "tier": "core"}
    assert [e["project"] for e in one["labels-by-project"]] == ["core", "demo"]


def test_ac19_create_with_labels_and_edit_them(tmp_path, serve_project):
    core, _ = flat_family(tmp_path)
    served = serve_project(core)
    answer = served.post("/api/taxonomy", {"name": "Invoice",
                                           "labels": {"audience": "public",
                                                      "tier": "core"}})
    assert answer.status == 201, answer.body
    state = term_file(core, "invoice")
    assert state_of(state)["labels"] == {"audience": "public", "tier": "core"}
    revision = served.get("/api/taxonomy/invoice").json["coreRevision"]
    answer = served.patch("/api/taxonomy/invoice", {
        "revision": revision,
        "fields": {"labels": {"audience": "internal", "tier": None, "team": "billing"}}})
    assert answer.status == 200, answer.body
    assert state_of(state)["labels"] == {"audience": "internal", "tier": None,
                                         "team": "billing"}
    assert answer.json["term"]["labels"] == {"audience": "internal", "team": "billing"}


@pytest.mark.parametrize("labels", [{"Bad_Key": "x"}, {"a": ""}, {"a": "x\ny"},
                                    {"a": 3}, ["a"]])
def test_ac20_a_bad_label_is_400_and_writes_nothing(tmp_path, serve_project, labels):
    core, _ = flat_family(tmp_path)
    served = serve_project(core)
    state = write_term(core, "invoice", labels={"tier": "core"})
    before = state.read_bytes()
    revision = served.get("/api/taxonomy/invoice").json["coreRevision"]
    answer = served.patch("/api/taxonomy/invoice", {
        "revision": revision, "fields": {"name": "Renamed", "labels": labels}})
    assert answer.status == 400, answer.body
    assert state.read_bytes() == before
    answer = served.post("/api/taxonomy", {"name": "Other", "labels": labels})
    assert answer.status == 400, answer.body
    assert not term_file(core, "other").exists()


def test_ac20_a_stale_label_edit_is_409_and_writes_nothing(tmp_path, serve_project):
    core, _ = flat_family(tmp_path)
    served = serve_project(core)
    state = write_term(core, "invoice", labels={"tier": "core"})
    revision = served.get("/api/taxonomy/invoice").json["coreRevision"]
    FsTaxonomyStore.open(core).update_term("invoice", description="elsewhere")
    before = state.read_bytes()
    answer = served.patch("/api/taxonomy/invoice", {
        "revision": revision, "fields": {"labels": {"tier": None}}})
    assert answer.status == 409, answer.body
    assert state.read_bytes() == before


def test_ac14_a_web_rename_keeps_the_labels(tmp_path, serve_project):
    core, _ = flat_family(tmp_path)
    served = serve_project(core)
    state = write_term(core, "invoice", labels={"audience": "public"})
    revision = served.get("/api/taxonomy/invoice").json["coreRevision"]
    answer = served.patch("/api/taxonomy/invoice", {
        "revision": revision, "fields": {"name": "Bill"}})
    assert answer.status == 200, answer.body
    assert state_of(state)["labels"] == {"audience": "public"}
