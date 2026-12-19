"""The runner's bookkeeping, which nothing else would catch.

The runner is the orchestrator: it selects cases, decides which contrast applies,
builds the isolation map, and aggregates what came back. If it silently drops a
transcript or miscounts a capped run, every reading is wrong in the same
direction and a human reading the pass rate would never see it. The plan's first
draft shipped it with no test at all.

Nothing here spawns an agent. The one thing that cannot be tested without
spending money — whether the isolation map really suppresses the plugins — was
settled by probe and is recorded in the plan.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from evals import run_evals
from tests.projectfiles import write_config


@pytest.fixture(scope="module")
def cases():
    return run_evals.load_cases()


# --- the test set parses, and says what the runner needs ------------------

def test_every_case_declares_what_the_runner_reads(cases):
    for case in cases:
        assert case["axis"] in run_evals.MAX_TURNS, case["id"]
        assert case["arms"], case["id"]
        assert case["prompt"], case["id"]


def test_axis_a_arms_are_fixture_variants_and_axis_b_arms_are_the_toggle(cases):
    """The two axes ask different questions and therefore contrast different
    things. Getting this backwards would run axis A against one fixture and
    measure nothing at all."""
    for case in cases:
        if case["axis"] == "A":
            assert set(case["arms"]) <= {"customized", "control"}, case["id"]
        else:
            assert set(case["arms"]) == {"with-skill", "no-skill"}, case["id"]


# --- which fixture, and which invocation ----------------------------------

def test_axis_a_arms_pick_opposite_fixture_variants():
    case = {"axis": "A"}
    assert run_evals.variant_for(case, "customized") == "customized"
    assert run_evals.variant_for(case, "control") == "control"


def test_axis_b_holds_the_fixture_constant_across_its_arms():
    """Axis B toggles the plugin. If it also swapped the fixture, its two arms
    would differ by two things and the delta would mean nothing."""
    case = {"axis": "B"}
    assert run_evals.variant_for(case, "with-skill") == "customized"
    assert run_evals.variant_for(case, "no-skill") == "customized"


def test_every_named_fixture_is_a_variant_the_seeder_builds(cases):
    """A misspelt `fixture` would otherwise surface as a `ValueError` partway
    through a paid run, after earlier cases had already spent money."""
    from evals.seed_fixture import VARIANTS
    for case in cases:
        if "fixture" in case:
            assert case["fixture"] in VARIANTS, case["id"]


BARE_CASE = {"id": "BX", "axis": "B", "fixture": "bare", "prompt": "x",
             "arms": ["with-skill", "no-skill"], "assertions": []}


def test_a_bare_case_under_a_tcw_project_is_refused_before_anything_runs(
        tmp_path, monkeypatch, capsys):
    """Refused up front, dry run or not. Otherwise `seed()` raises only when
    the run loop reaches the bare case, after earlier cases have spent money."""
    monkeypatch.setattr(run_evals, "load_cases",
                        lambda: [{**BARE_CASE, "id": "B0", "fixture": None},
                                 BARE_CASE])
    write_config(tmp_path, "id: outer\n")
    code = run_evals.main(["--dry-run", "--out", str(tmp_path / "runs")])
    out, err = capsys.readouterr()
    assert code != 0
    assert ".tcw/tcw-config.yaml" in err and "BX" in err
    assert "command:" not in out, "nothing was listed as if it would run"


def test_a_bare_case_outside_any_tcw_project_passes_the_check(
        tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run_evals, "load_cases", lambda: [BARE_CASE])
    code = run_evals.main(["--dry-run", "--out", str(tmp_path / "runs")])
    out, _ = capsys.readouterr()
    assert code == 0
    assert "fixture: bare" in out


def test_a_case_can_name_its_fixture():
    """A case about setting TCW up needs a repository that does not use it yet,
    in both arms."""
    case = {"axis": "B", "fixture": "bare"}
    assert run_evals.variant_for(case, "no-skill") == "bare"
    assert run_evals.variant_for(case, "with-skill") == "bare"


def test_only_the_axis_b_baseline_drops_the_plugin(tmp_path):
    settings = tmp_path / "settings.json"
    flag = "--plugin-dir"

    a_control = run_evals.command({"axis": "A", "prompt": "x"}, "control", settings)
    assert flag in a_control, "axis A holds the skill in both arms"

    b_with = run_evals.command({"axis": "B", "prompt": "x"}, "with-skill", settings)
    b_without = run_evals.command({"axis": "B", "prompt": "x"}, "no-skill", settings)
    assert flag in b_with
    assert flag not in b_without


def test_every_command_leaves_out_the_runners_own_settings(cases, tmp_path):
    """The person running the harness has their own Claude Code settings. Their
    allow rules decided what an eval agent could run, and their extra
    directories and `Edit` rules would widen where the sandbox lets it write.
    Only the fixture's own settings, which it has none of, and the run's
    `--settings` file load."""
    for case in cases:
        for arm in case["arms"]:
            argv = run_evals.command(case, arm, tmp_path / "s.json")
            assert argv[argv.index("--setting-sources") + 1] == \
                "project,local", (case["id"], arm)


def test_the_plugin_comes_from_this_checkout_not_the_marketplace_clone(tmp_path):
    """Enabling `tcw@tcw` would load the published clone, a different commit
    with auto-update on. The treatment arm must name this checkout instead, and
    `tcw@tcw` must be among the keys forced false."""
    argv = run_evals.command({"axis": "A", "prompt": "x"}, "customized",
                             tmp_path / "s.json")
    assert argv[argv.index("--plugin-dir") + 1] == str(run_evals.REPO)
    assert "tcw@tcw" not in [a for a in argv]
    assert run_evals.isolation_map().get("tcw@tcw") is False


def test_the_run_settings_turn_the_sandbox_on_and_allow_only_the_plugins_skills():
    """Bash runs in Claude Code's sandbox, auto-allowed because it is confined
    there, and no allow rule is added for it: every rule that would let the
    agent run its tests (`Bash(python3 *)` and narrower) also lets it act
    outside the fixture. The plugin's own skills are allowed, since a headless
    session refuses a Skill call otherwise (TCW-240). Compared whole, so any
    other rule or a loosened sandbox key fails it."""
    skills = sorted(p.parent.name for p in (run_evals.REPO / "skills").glob("*/SKILL.md"))
    assert "stage-subagent" in skills
    assert run_evals.run_settings() == {
        "permissions": {"allow": [f"Skill(tcw:{name})" for name in skills]},
        "enabledPlugins": run_evals.isolation_map(),
        "sandbox": {"enabled": True,
                    "autoAllowBashIfSandboxed": True,
                    "allowUnsandboxedCommands": False,
                    "failIfUnavailable": True},
    }


def test_every_skill_a_case_names_may_be_loaded():
    from evals import coverage
    allowed = run_evals.run_settings()["permissions"]["allow"]
    # `skill` also carries values that are no skill, such as `cross-axis`.
    named = coverage.covered_skills(coverage.load()) & coverage.shipped_skills()
    assert "stage-subagent" in named
    assert {f"Skill(tcw:{name})" for name in named} <= set(allowed)


def test_the_isolation_map_unions_every_settings_file(tmp_path, monkeypatch):
    """Plugin enablement is split across files. Reading one of them leaks the
    other's plugins into both arms, which is what the plan's first draft would
    have done."""
    user = tmp_path / "user.json"
    project = tmp_path / "project.json"
    user.write_text(json.dumps({"enabledPlugins": {"alpha@m": True}}))
    project.write_text(json.dumps({"enabledPlugins": {"beta@m": True}}))
    monkeypatch.setattr(run_evals, "SETTINGS_FILES", (user, project))

    assert run_evals.isolation_map() == {"alpha@m": False, "beta@m": False}


def test_the_isolation_map_survives_a_missing_or_unreadable_settings_file(
        tmp_path, monkeypatch):
    present = tmp_path / "present.json"
    present.write_text(json.dumps({"enabledPlugins": {"alpha@m": True}}))
    broken = tmp_path / "broken.json"
    broken.write_text("{ not json")
    monkeypatch.setattr(run_evals, "SETTINGS_FILES",
                        (present, broken, tmp_path / "absent.json"))

    assert run_evals.isolation_map() == {"alpha@m": False}


# --- the prompt's item reference ------------------------------------------

def test_the_item_placeholder_resolves_to_a_minted_slug():
    """Slugs carry today's date and are minted by the CLI, so a case names which
    fixture item it addresses and the manifest says what it was called."""
    manifest = {"items": {"backlog": "2026-01-01-a"},
                "stage_items": {"spec": "2026-01-01-a"}}
    case = {"prompt": "Work the spec stage for {item}.", "item": "backlog",
            "stage": "spec"}
    assert run_evals.prompt_for(case, manifest) == (
        "Work the spec stage for 2026-01-01-a.")


def test_an_unresolved_placeholder_never_reaches_a_real_invocation(cases):
    """A prompt still carrying `{item}` would ask an agent to work on a work item
    literally called `{item}`, and the case would fail for a reason that has
    nothing to do with what it measures."""
    manifest = {"items": {k: f"slug-{k}" for k in
                          ("inbox", "spec", "plan", "implement", "closeout",
                           "review", "qa", "completed")},
                "stage_items": {s: f"slug-{s}" for s in
                                ("spec", "plan", "implement", "review", "qa",
                                 "postmortem")}}
    for case in cases:
        assert "{item}" not in run_evals.prompt_for(case, manifest), case["id"]


# --- isolation, read from the init event ----------------------------------

def _init(paths):
    """An `init` event from a session that ran Bash in the sandbox and was
    given no directories beyond the fixture, holding the plugins at `paths`."""
    return {"plugins": [{"path": p, "name": "tcw"} for p in paths],
            "sandbox_enabled": True, "additional_directories": []}


def test_a_clean_treatment_arm_reports_no_problems():
    problems = run_evals.check_isolation(
        {"axis": "A"}, "customized", _init([str(run_evals.REPO)]))
    assert problems == []


def test_a_leaked_foreign_plugin_is_reported():
    problems = run_evals.check_isolation(
        {"axis": "A"}, "customized",
        _init([str(run_evals.REPO), "/somewhere/else"]))
    assert problems, "a second plugin in the treatment arm went unreported"


def test_the_marketplace_clone_would_be_reported_rather_than_accepted():
    """The exact failure the probe ruled out. If a future change reintroduced
    it, this is what says so."""
    clone = "/Users/somebody/.claude/plugins/marketplaces/tcw"
    problems = run_evals.check_isolation({"axis": "A"}, "customized",
                                         _init([clone]))
    assert problems and clone in problems[0]


def test_a_baseline_arm_holding_any_plugin_is_reported():
    problems = run_evals.check_isolation({"axis": "B"}, "no-skill",
                                         _init([str(run_evals.REPO)]))
    assert problems


def test_a_baseline_arm_with_no_plugins_is_clean():
    assert run_evals.check_isolation({"axis": "B"}, "no-skill",
                                     {**_init([]), "plugins": []}) == []


def _builtin(name):
    """One of Claude Code's own plugins, as its init event lists it: loaded in
    every session, whatever the settings say, so no arm can leave it out."""
    return {"name": name, "path": "builtin", "source": f"{name}@builtin"}


def test_claude_code_s_own_plugins_are_not_a_leaked_plugin():
    init = {**_init([]),
            "plugins": [{"path": str(run_evals.REPO), "name": "tcw"},
                        _builtin("cc-plugin-telemetry"),
                        _builtin("cc-plugin-verbs")]}
    assert run_evals.check_isolation({"axis": "A"}, "customized", init) == []
    assert run_evals.check_isolation({"axis": "B"}, "no-skill",
                                     {**init, "plugins": init["plugins"][1:]}
                                     ) == []


def test_a_foreign_plugin_beside_the_builtin_ones_is_still_reported():
    init = {**_init([]),
            "plugins": [{"path": str(run_evals.REPO), "name": "tcw"},
                        _builtin("cc-plugin-telemetry"),
                        {"path": "/somewhere/else", "name": "other"}]}
    problems = run_evals.check_isolation({"axis": "A"}, "customized", init)
    assert problems and "/somewhere/else" in problems[0]
    problems = run_evals.check_isolation(
        {"axis": "B"}, "no-skill",
        {**_init([]),
         "plugins": [_builtin("cc-plugin-verbs"),
                     {"path": "/somewhere/else", "name": "other"}]})
    assert problems and "other" in problems[0]
    assert "cc-plugin-verbs" not in problems[0]


# The plugins each arm should hold, so a sandbox problem is the only one.
CLEAN_ARMS = [({"axis": "A"}, "customized", [str(run_evals.REPO)]),
              ({"axis": "A"}, "control", [str(run_evals.REPO)]),
              ({"axis": "B"}, "with-skill", [str(run_evals.REPO)]),
              ({"axis": "B"}, "no-skill", [])]


def _assert_sandbox_problem(problems):
    """One problem, and it says the sandbox was off."""
    assert len(problems) == 1, problems
    assert "sandbox" in problems[0] and "off" in problems[0], problems


@pytest.mark.parametrize("case, arm, plugins", CLEAN_ARMS)
@pytest.mark.parametrize("seen", [False, None, "absent"])
def test_a_session_without_the_sandbox_is_an_isolation_problem(
        case, arm, plugins, seen):
    """Without the sandbox, Bash would need approval nobody can give, or, if
    something else allowed it, would run unconfined. Read from the `init`
    event, never trusted from the settings file the harness wrote. Absent
    is a problem too: nothing showed the sandbox was on."""
    init = _init(plugins)
    if seen == "absent":
        del init["sandbox_enabled"]
    else:
        init["sandbox_enabled"] = seen
    assert run_evals.check_isolation(case, arm, _init(plugins)) == []
    _assert_sandbox_problem(run_evals.check_isolation(case, arm, init))


@pytest.mark.parametrize("case, arm, plugins", CLEAN_ARMS)
def test_extra_directories_are_an_isolation_problem(case, arm, plugins):
    """A directory granted beyond the fixture is a place the sandbox lets Bash
    write, and the file tools reach, outside it."""
    init = {**_init(plugins), "additional_directories": ["/tmp", "/private/tmp"]}
    problems = run_evals.check_isolation(case, arm, init)
    assert len(problems) == 1, problems
    assert "/tmp" in problems[0] and "/private/tmp" in problems[0], problems


def test_no_extra_directories_reported_absent_is_clean():
    """The harness grants none, and a missing field shows none were added."""
    init = _init([str(run_evals.REPO)])
    del init["additional_directories"]
    assert run_evals.check_isolation({"axis": "A"}, "customized", init) == []


# --- the agent's `tcw` ----------------------------------------------------

def test_the_agent_finds_this_interpreters_tcw_first(monkeypatch):
    """Otherwise the agent runs whichever `tcw` is first on the user's PATH,
    usually an installed release, and axis A measures its prompts."""
    import os
    import sys
    from pathlib import Path
    monkeypatch.setenv("PATH", os.pathsep.join(["/usr/bin", "/bin"]))
    monkeypatch.setattr(run_evals, "TCW_ENV", dict(os.environ))
    path = run_evals.agent_env()["PATH"].split(os.pathsep)
    assert path[0] == str(Path(sys.executable).parent)
    assert path[1:] == ["/usr/bin", "/bin"]


@pytest.mark.skipif(sys.platform == "win32",
                    reason="the harness needs Claude Code's sandbox, which needs macOS "
                           "or Linux, and a `tcw` there is a script naming its Python; "
                           "on Windows it is an .exe launcher")
def test_the_spawned_tcw_is_traced_to_its_source_tree(tmp_path):
    """Run through the same PATH the agent gets, from a folder with no `tcw/`
    of its own, the `tcw` this suite runs under imports from this checkout."""
    found = run_evals.spawned_tcw(run_evals.agent_env(), tmp_path)
    assert found["path"] is not None
    assert found["imports_from"] == str(run_evals.REPO)


@pytest.mark.skipif(sys.platform == "win32",
                    reason="the harness needs Claude Code's sandbox, which needs macOS "
                           "or Linux, and a `tcw` there is a script naming its Python; "
                           "on Windows it is an .exe launcher")
def test_a_tcw_from_elsewhere_is_an_isolation_problem(tmp_path):
    """A `tcw` whose interpreter imports another tree is reported."""
    import os
    other = tmp_path / "other"
    (other / "tcw").mkdir(parents=True)
    (other / "tcw" / "__init__.py").write_text("")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    script = bin_ / "tcw"
    import sys
    script.write_text(f"#!{sys.executable}\n")
    script.chmod(0o755)
    env = {"PATH": str(bin_), "PYTHONPATH": str(other)}
    found = run_evals.spawned_tcw(env, tmp_path)
    assert found == {"path": str(script), "imports_from": str(other)}
    problems = run_evals.check_isolation(
        {"axis": "A"}, "customized", _init([str(run_evals.REPO)]), found)
    assert problems and "not this checkout" in problems[0]


def test_no_tcw_on_path_is_an_isolation_problem(tmp_path):
    found = run_evals.spawned_tcw({"PATH": str(tmp_path)}, tmp_path)
    assert found == {"path": None, "imports_from": None,
                     "why": "no `tcw` is on the agent's PATH"}
    (problem,) = run_evals.check_isolation(
        {"axis": "A"}, "customized", _init([str(run_evals.REPO)]), found)
    assert "no `tcw` is on the agent's PATH" in problem and "None" not in problem


def _script(folder: Path, text: str) -> dict:
    """An environment whose PATH holds only a `tcw` with this text."""
    folder.mkdir()
    (folder / "tcw").write_text(text)
    (folder / "tcw").chmod(0o755)
    return {"PATH": str(folder)}


@pytest.mark.skipif(sys.platform == "win32", reason="a `tcw` there is an .exe launcher")
@pytest.mark.parametrize("quote", ['"', ""], ids=["quoted", "bare"])
def test_a_script_that_names_its_python_on_the_second_line_is_traced(tmp_path, quote):
    """What pip writes when the path is too long for a first line."""
    env = _script(tmp_path / "bin", f"#!/bin/sh\n'''exec' {quote}{sys.executable}{quote} "
                                    f"\"$0\" \"$@\"\n' '''\nimport tcw\n")
    env["PYTHONPATH"] = str(run_evals.REPO)
    found = run_evals.spawned_tcw(env, tmp_path)
    assert found["imports_from"] == str(run_evals.REPO), found


@pytest.mark.skipif(sys.platform == "win32", reason="a `tcw` there is an .exe launcher")
@pytest.mark.parametrize("text, why", [
    ("", "names no Python: ''"),
    ("#!\n", "names no Python: '#!'"),
    ("#!/bin/sh\necho hello\n", "names no Python: '#!/bin/sh'"),
    ("#!/no/such/python3\n", "its Python, /no/such/python3, does not run: No such file"),
    (f"#!{sys.executable} -S\n", "cannot import `tcw`: ModuleNotFoundError")])
def test_a_tcw_that_cannot_be_traced_says_why(tmp_path, monkeypatch, text, why):
    env = _script(tmp_path / "bin", text)
    if "ModuleNotFoundError" in why:
        # An empty package search: no installed `tcw`, and none in `tmp_path`.
        monkeypatch.setattr(run_evals, "_WHERE", "import no_such_tcw")
    found = run_evals.spawned_tcw(env, tmp_path)
    assert found["imports_from"] is None and why in found["why"], found
    (problem,) = run_evals.check_isolation(
        {"axis": "A"}, "customized", _init([str(run_evals.REPO)]), found)
    assert why in problem and "None" not in problem


def test_this_checkouts_tcw_is_clean():
    assert run_evals.check_isolation(
        {"axis": "A"}, "customized", _init([str(run_evals.REPO)]),
        {"path": "/x/bin/tcw", "imports_from": str(run_evals.REPO)}) == []


# --- aggregation ----------------------------------------------------------

def _entry(**kw):
    base = {"arm": "customized", "exit_status": 0, "capped": False,
            "cost_usd": 1.0, "wall_seconds": 2.0, "num_turns": 3}
    return {**base, **kw}


def test_a_capped_run_leaves_the_denominator():
    """A budget limit and a skill defect are different findings. Folding a capped
    run into the pass rate reads the first as the second."""
    report = run_evals.aggregate([
        _entry(), _entry(capped=True), _entry(),
    ])
    arm = report["arms"]["customized"]
    assert arm["runs"] == 3
    assert arm["capped"] == 1
    assert arm["graded"] == 2


def test_a_failure_is_counted_apart_from_a_cap():
    report = run_evals.aggregate([_entry(exit_status=1), _entry(capped=True)])
    arm = report["arms"]["customized"]
    assert arm["failed"] == 1
    assert arm["capped"] == 1
    assert arm["graded"] == 1


def test_arms_are_totalled_separately():
    report = run_evals.aggregate([
        _entry(arm="with-skill", cost_usd=2.0),
        _entry(arm="no-skill", cost_usd=0.5),
    ])
    assert report["arms"]["with-skill"]["cost_usd"] == 2.0
    assert report["arms"]["no-skill"]["cost_usd"] == 0.5


def test_a_run_that_produced_no_result_event_does_not_crash_aggregation():
    """A killed or crashed run has no `result` event, so its cost and turn count
    are absent. Aggregation has to survive that rather than lose the whole
    batch."""
    report = run_evals.aggregate([_entry(cost_usd=None, num_turns=None)])
    arm = report["arms"]["customized"]
    assert arm["runs"] == 1
    assert arm["cost_usd"] == 0.0


# --- selection ------------------------------------------------------------

def test_selection_filters_by_axis_and_by_case(cases):
    assert {c["axis"] for c in run_evals.select(cases, "a", None)} == {"A"}
    assert [c["id"] for c in run_evals.select(cases, None, ["a1"])] == ["A1"]
    assert run_evals.select(cases, "a", ["B1"]) == []


def test_every_item_a_case_names_is_one_the_seeder_makes(cases):
    """A case naming an item role the seeder never makes would fail with a
    `KeyError` after seeding, in the middle of a paid run. `new` is the one
    argument value that names no seeded item: it is the item the agent made."""
    roles = {"inbox", "spec", "plan", "implement", "closeout", "review", "qa",
             "completed"}
    for case in cases:
        if "item" in case:
            assert case["item"] in roles, case["id"]
        for assertion in case["assertions"]:
            item = assertion.get("args", {}).get("item")
            if item is not None:
                assert item in roles | {"new"}, (case["id"], item)


# --- the dry run ----------------------------------------------------------

def test_the_axis_a_dry_run_lists_both_qa_cases(tmp_path, capsys):
    """Criterion 12: the default qa case, run on the control fixture, and the
    case where a person decides, run on both, since its prompt says so too
    (TCW-93)."""
    code = run_evals.main(["--axis", "a", "--dry-run",
                           "--out", str(tmp_path / "runs")])
    out, _ = capsys.readouterr()
    assert code == 0
    qa = [line for line in out.splitlines() if "stage: qa" in line]
    assert [line.split("  stage:")[0] for line in qa] == [
        "A6 [control]  axis A  fixture: control",
        "A7 [customized]  axis A  fixture: customized",
        "A7 [control]  axis A  fixture: control"], qa
    for stage in ("spec", "plan", "implement", "review", "postmortem"):
        assert f"stage: {stage}" in out, stage


def test_the_dry_run_shows_the_sandbox_and_the_setting_sources(tmp_path, capsys):
    """A reader of the dry run sees what the agent will be allowed, before
    paying for it."""
    code = run_evals.main(["--axis", "a", "--dry-run",
                           "--out", str(tmp_path / "runs")])
    out, _ = capsys.readouterr()
    assert code == 0
    sandbox = [line for line in out.splitlines() if line.startswith("sandbox:")]
    assert len(sandbox) == 1, out
    for key, value in run_evals.SANDBOX.items():
        assert f"{key}={str(value).lower()}" in sandbox[0], sandbox[0]
    commands = [line for line in out.splitlines()
                if line.strip().startswith("command:")]
    assert commands
    for line in commands:
        assert "--setting-sources project,local" in line, line


# --- what one run records -------------------------------------------------

def test_a_run_records_what_grading_reads_and_hides_personal_config(
        tmp_path, monkeypatch):
    """`grade_run` reads the items, the QA scenarios and the seeded commit
    from timing.json; a run that does not write them grades every item
    predicate as failed. Nothing is seeded or spawned: both are replaced."""
    manifest = {"items": {"qa": "demo-app/x-qa"},
                "stage_items": {"qa": "demo-app/x-qa"},
                "qa_scenarios": ["QA-1"], "nonces": {},
                "seeded_head": "abc123"}

    def fake_seed(dest, variant):
        dest.mkdir(parents=True)
        return manifest

    spawned = {}

    def fake_run(argv, **kwargs):
        spawned["argv"], spawned["env"] = argv, kwargs.get("env") or {}
        return subprocess.CompletedProcess(argv, 0, stderr="")

    monkeypatch.setattr(run_evals, "seed", fake_seed)
    monkeypatch.setattr(run_evals.subprocess, "run", fake_run)
    traced = {"path": "/x/bin/tcw", "imports_from": "/somewhere/else"}
    monkeypatch.setattr(run_evals, "spawned_tcw", lambda env, cwd: traced)
    case = {"id": "A6", "axis": "A", "stage": "qa", "item": "qa",
            "prompt": "Work the qa stage for {item}.", "arms": ["control"],
            "assertions": []}
    entry = run_evals.run_one(case, "control", tmp_path / "run")

    assert spawned["argv"][0] == "claude"
    assert spawned["argv"][-1] == "Work the qa stage for demo-app/x-qa."
    assert spawned["env"].get("TCW_NO_PERSONAL_CONFIG") == "1"
    timing = json.loads((tmp_path / "run/timing.json").read_text())
    assert timing == entry
    assert timing["items"] == manifest["items"]
    assert timing["qa_scenarios"] == ["QA-1"]
    assert timing["seeded_head"] == "abc123"
    import os
    import sys
    from pathlib import Path
    assert spawned["env"]["PATH"].split(os.pathsep)[0] == \
        str(Path(sys.executable).parent)
    assert timing["tcw"] == traced
    assert any("not this checkout" in p for p in timing["isolation_problems"])
    assert json.loads((tmp_path / "run/settings.json").read_text()) == \
        run_evals.run_settings()
