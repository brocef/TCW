"""What `tcw serve` answers names files from the served project's folder,
wherever the server was started (TCW-135)."""

from __future__ import annotations

import subprocess
import sys

import pytest

from tests.objectcli import item, project, store

STATE = "docs/taxonomy/admin/tcw-taxonomy.yaml"


@pytest.mark.parametrize("started_in", [".", "docs/taxonomy"])
def test_a_message_names_a_file_from_the_projects_folder(records_root, serve_project,
                                                         monkeypatch, started_in):
    state = records_root / STATE
    state.write_text(state.read_text(encoding="utf-8") + "labels: 3\n", encoding="utf-8")
    monkeypatch.chdir(records_root / started_in)
    served = serve_project(records_root)
    revision = served.get("/api/taxonomy/admin").json["coreRevision"]
    answer = served.patch("/api/taxonomy/admin",
                          {"revision": revision, "fields": {"labels": {"tier": "one"}}})
    assert answer.status == 400, answer.text
    assert f"{STATE}: labels is not a mapping" in answer.text, answer.text
    assert records_root.as_posix() not in answer.text, answer.text


@pytest.mark.parametrize("started_in", [".", "docs"])
def test_a_warning_on_a_save_names_files_from_the_projects_folder(tmp_path, serve_project,
                                                                  monkeypatch, started_in):
    root = project(tmp_path, work={})
    item(root, "2026-01-01-x", **{"blocked-by": ["demo.work/2026-01-01-gone"]})
    folder = store(root, "work") / "2026-01-01-x"
    (folder / "capabilities.yaml").write_text("a: [1", encoding="utf-8")
    monkeypatch.chdir(root / started_in)
    served = serve_project(root)
    answer = served.patch("/api/work/2026-01-01-x", {
        "changes": {"title": "New"}, "expected": {"title": served.get(
            "/api/work/2026-01-01-x").json["item"]["title"]}})
    assert answer.status == 200, answer.text
    named = "docs/work/2026-01-01-x/capabilities.yaml"
    warnings = answer.json["warnings"]
    assert named in [w["where"] for w in warnings], answer.text
    said = " ".join(w["where"] + " " + w["message"] for w in warnings)
    # The item's own `path` property is a full path; no warning holds one.
    assert "2026-01-01-gone" in said and f'"{named}"' in said, said
    assert root.name + "/docs" not in said, said


@pytest.mark.parametrize("started_in, said", [(".", False), ("docs/taxonomy", True)])
def test_a_server_started_elsewhere_says_where_paths_are_from(records_root, started_in, said):
    run = subprocess.Popen([sys.executable, "-m", "tcw.cli", "serve", "--no-open", "--port", "0"],
                           cwd=records_root / started_in, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, text=True, encoding="utf-8")
    try:
        first = run.stdout.readline()
        assert first.startswith("http://127.0.0.1:"), first
    finally:
        run.kill()
        out, err = run.communicate(timeout=30)
    assert out == "", (out, err)
    # The line comes before the address, so it is there once the address is.
    lines = [line for line in err.splitlines() if "paths are shown" in line]
    assert len(lines) == said, err
    assert all(line.startswith("serving ") and line.endswith("/r; paths are shown from there")
               for line in lines), err


@pytest.mark.parametrize("said, shown", [
    ('in "{root}/docs/a.yaml", line 1', 'in "docs/a.yaml", line 1'),
    ("{root}/docs/a.yaml: wrong", "docs/a.yaml: wrong"),
    ("https://example.org{root}/docs/a", "https://example.org{root}/docs/a"),
    ("/mnt{root}/docs/a", "/mnt{root}/docs/a"), ("{root}-old/a", "{root}-old/a")])
def test_only_a_path_of_the_project_is_shortened(said, shown):
    from pathlib import Path
    from tcw.findings import Finding
    from tcw.output import path_text
    from tcw.serve.records import finding_record
    root = Path("/srv/project")
    made = finding_record(Finding("error", "x", said.format(root=path_text(root))), root)
    assert made["message"] == shown.format(root=path_text(root))
