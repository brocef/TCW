"""Spawn each eval case in each of its arms, and capture what happened.

One case × one arm is one run: seed a fresh fixture at the right variant, invoke
the harness with the fixture as its working directory, capture the transcript and
the timing, and leave the mutated fixture for `grade.py` to read.

**Which contrast applies is read from the case, not remembered.** Axis A arms are
the *fixture variant* (`customized` against `control`) and both hold the skill,
because axis A asks whether a project's bound instructions reach the agent. Axis
B arms are the *plugin toggle* against one fixture, because axis B asks what
holding the skill adds.

Three things here were settled by probe rather than by argument, and each
replaces something the plan's first draft had wrong:

* **The plugin comes from this checkout**, via `--plugin-dir`. Enabling
  `tcw@tcw` instead loads `~/.claude/plugins/marketplaces/tcw`, which is a
  different commit with `autoUpdate: true` — so the arm could shift underneath a
  sequential run, and no refinement would be visible until it was pushed.
* **The isolation map is the union of every settings file**, not one of them.
  Plugin enablement is split between the user's file and the project's. Reading
  either alone leaks.
* **Isolation is asserted from the `init` event**, which carries `plugins` and
  `skills` as structured fields, rather than by asking a model to report on
  itself.
* **The `tcw` the agent runs comes from this checkout too.** The agent finds
  `tcw` on PATH, and the first one there is usually an installed release, so a
  run would measure that release's stage prompts rather than this checkout's.
  The runner puts this interpreter's own folder first on the agent's PATH and
  records where the `tcw` found there imports from.

One more was settled by reading Claude Code's settings and an A8 stream
(TCW-223); the probe that confirms it is in that item's plan:

* **Bash runs in Claude Code's sandbox, and the runner's own settings stay
  out.** A headless session cannot ask for approval, so without the sandbox
  every command not already allowed is refused, `python3` included, and an
  implement case can never run a test. No allow rule is added instead: any
  rule that lets the agent run its tests also lets it act outside the
  fixture. The settings of the person running the harness are not loaded,
  because their allow rules decided what an agent could run and their extra
  directories would widen where the sandbox lets it write. The isolation
  check reads from the `init` event that the sandbox was on and that no
  directory was added.

Results land in a run directory outside the repository. Measurements are
disposable; the instrument is not.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from evals.coverage import shipped_skills
from evals.seed_fixture import TCW_ENV, refuse_bare_inside_a_project, seed

REPO = Path(__file__).resolve().parent.parent
EVALS = Path(__file__).with_name("evals.json")

# Every settings file that can carry `enabledPlugins`, most general first. The
# union of their keys is what has to be forced false; the plan's first draft said
# "the settings file", singular, and either one alone leaks into both arms.
SETTINGS_FILES = (
    Path.home() / ".claude/settings.json",
    REPO / ".claude/settings.json",
    REPO / ".claude/settings.local.json",
)

# Axis A cases produce one artifact; axis B cases walk several lifecycle stages.
MAX_TURNS = {"A": 30, "B": 60}


def load_cases() -> list[dict]:
    return json.loads(EVALS.read_text(encoding="utf-8"))["cases"]


def isolation_map() -> dict[str, bool]:
    """Every known plugin key, forced false.

    Derived rather than hardcoded, so a newly installed plugin cannot leak into a
    future run. `tcw@tcw` is forced false too: the treatment arm gets the plugin
    from `--plugin-dir`, pointed at this checkout.
    """
    keys: set[str] = set()
    for path in SETTINGS_FILES:
        try:
            keys.update(json.loads(path.read_text(encoding="utf-8")).get("enabledPlugins", {}))
        except (OSError, json.JSONDecodeError):
            continue
    return {key: False for key in sorted(keys)}


# Bash runs in Claude Code's sandbox, which lets it write only inside the
# fixture (and the sandbox's own temporary folder) and reach no network host.
# Inside it, Bash needs no approval, so an agent can run the fixture's tests in
# a session nobody can answer prompts in. No allow rule is added instead: a
# rule such as `Bash(python3 *)` matches the start of a command, so it also
# allows `python3 -c "<anything>"`, anywhere. A command may not retry outside
# the sandbox, and a session whose sandbox cannot start refuses to start
# rather than running unconfined.
SANDBOX = {
    "enabled": True,
    "autoAllowBashIfSandboxed": True,
    "allowUnsandboxedCommands": False,
    "failIfUnavailable": True,
}


def skill_rules() -> list[str]:
    """One allow rule for each skill of this checkout's plugin. A headless
    session refuses a Skill call that no rule allows, and the person's own
    settings, which may hold such a rule, are not loaded (TCW-240). Each is
    the exact form the refusal itself names. A rule names a skill and no
    folder, so it does not widen where the sandbox lets Bash write."""
    return [f"Skill(tcw:{name})" for name in sorted(shipped_skills())]


def run_settings() -> dict:
    """The settings file each run passes with `--settings`."""
    return {"enabledPlugins": isolation_map(), "permissions": {"allow": skill_rules()},
            "sandbox": dict(SANDBOX)}


def prompt_for(case: dict, manifest: dict | None) -> str:
    """The case's prompt with `{item}` resolved to a real slug.

    The slug carries today's date and is minted by the CLI, so it cannot be
    written into `evals.json`. A case names *which* fixture item it addresses and
    the manifest says what that item ended up called.
    """
    text = case["prompt"]
    if "{item}" not in text:
        return text
    if manifest is None:
        return text.replace("{item}", "<slug, resolved after seeding>")
    key = case.get("item")
    slug = (manifest["items"][key] if key
            else manifest["stage_items"][case["stage"]])
    return text.replace("{item}", slug)


def command(case: dict, arm: str, settings_path: Path,
            manifest: dict | None = None) -> list[str]:
    """The full invocation for one case in one arm.

    `--setting-sources project,local` leaves out the settings file of the
    person running the harness. Its allow rules would decide what the agent
    may run, and Claude Code counts its extra directories and `Edit` allow
    rules as places the sandbox lets Bash write. The fixture has no settings
    of its own, so only the `--settings` file shapes the session.
    """
    argv = ["claude", "-p",
            "--settings", str(settings_path),
            "--setting-sources", "project,local",
            "--permission-mode", "acceptEdits",
            "--max-turns", str(MAX_TURNS[case["axis"]]),
            "--output-format", "stream-json", "--verbose"]
    # Axis A holds the skill in both arms; only axis B's baseline drops it.
    if not (case["axis"] == "B" and arm == "no-skill"):
        argv += ["--plugin-dir", str(REPO)]
    argv.append(prompt_for(case, manifest))
    return argv


def variant_for(case: dict, arm: str) -> str:
    """The name of this run's fixture variant (see `seed_fixture.VARIANTS`).

    A case's own `fixture` key wins. Otherwise axis A's arms *are* the variants,
    and axis B toggles the plugin instead and runs against the customized
    project in both arms, so its two arms differ only by the thing axis B is
    measuring.
    """
    if case.get("fixture"):
        return case["fixture"]
    if case["axis"] == "A":
        return "customized" if arm == "customized" else "control"
    return "customized"


def read_init(transcript: Path) -> dict:
    """The `init` event, which carries what was actually loaded."""
    for line in transcript.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event.get("subtype") == "init":
            return event
    return {}


def agent_env() -> dict[str, str]:
    """The environment the spawned agent gets: no personal configuration, and
    this interpreter's folder first on PATH, so the `tcw` its shell finds is
    the one installed beside the interpreter running the harness."""
    env = dict(TCW_ENV)
    first = str(Path(sys.executable).parent)
    env["PATH"] = os.pathsep.join([first, *[p for p in env.get("PATH", "").split(
        os.pathsep) if p and p != first]])
    return env


_WHERE = ("import pathlib, tcw; "
          "print(pathlib.Path(tcw.__file__).resolve().parent.parent)")


#: The second line of a console script whose Python's path is too long for a
#: first line, or has a space: pip then writes `#!/bin/sh` first, and here the
#: command that runs the script with that Python.
_EXEC_LINE = re.compile(r"""'''exec'\s+(?:"([^"]+)"|(\S+))""")


def spawned_tcw(env: dict[str, str], cwd: Path) -> dict:
    """Which `tcw` the agent's shell will find, and which source tree it
    imports from, found the way the agent will find it: through `env`'s PATH,
    from `cwd`. A console script names its interpreter on its first line, or
    on its second (`_EXEC_LINE`), so that interpreter is asked where `tcw`
    comes from. Where that is not known, `why` says the reason."""
    def unknown(why: str) -> dict:
        return {"path": found, "imports_from": None, "why": why}
    found = shutil.which("tcw", path=env.get("PATH"))
    if found is None:
        return unknown("no `tcw` is on the agent's PATH")
    try:
        lines = Path(found).read_text(encoding="utf-8", errors="replace"
                                      ).splitlines()[:2]
    except OSError as error:
        return unknown(f"it cannot be read: {error.strerror or error}")
    first = lines[0] if lines else ""
    words = first[2:].split() if first.startswith("#!") else []
    interpreter = words[0] if words else ""
    if Path(interpreter).name == "sh" and len(lines) > 1:
        named = _EXEC_LINE.match(lines[1])
        if named:
            interpreter = named[1] or named[2]
    if "python" not in Path(interpreter).name:
        return unknown(f"its first line names no Python: {first[:80]!r}")
    try:
        proc = subprocess.run([interpreter, "-c", _WHERE], cwd=str(cwd), env=env,
                              capture_output=True, text=True, encoding="utf-8",
                              stdin=subprocess.DEVNULL)
    except OSError as error:
        return unknown(f"its Python, {interpreter}, does not run: {error.strerror or error}")
    if proc.returncode != 0:
        said = proc.stderr.strip().splitlines()
        return unknown(f"its Python, {interpreter}, cannot import `tcw`: "
                       f"{said[-1] if said else f'exit {proc.returncode}'}")
    return {"path": found, "imports_from": proc.stdout.strip()}


def tcw_source(tcw: dict) -> str:
    """Where a `spawned_tcw` result imports from, or why that is not known."""
    if tcw.get("imports_from"):
        return f"imports from {tcw['imports_from']}"
    return f"could not be traced to a source tree ({tcw.get('why') or 'no reason recorded'})"


def check_isolation(case: dict, arm: str, init: dict,
                    tcw: dict | None = None) -> list[str]:
    """Complaints about what the harness loaded. Empty means clean.

    Asserted rather than trusted: a silently-merged settings file would make
    every number wrong in the same direction, which is the failure a human
    reading a pass rate could never spot. `tcw` is what `spawned_tcw` found;
    a `tcw` that does not import from this checkout runs other stage prompts
    than the ones under test.
    """
    problems = []
    if tcw is not None and tcw.get("imports_from") != str(REPO):
        whose = f"the agent's `tcw` ({tcw['path']})" if tcw.get("path") else \
            "the agent's `tcw`"
        problems.append(f"{whose} {tcw_source(tcw)}" + (
            f", not this checkout ({REPO})" if tcw.get("imports_from") else
            f", so whether it is this checkout's ({REPO}) is not known"))
    # Claude Code's own plugins are listed with the path `builtin` and load in
    # every session whatever the settings say, so both arms carry the same
    # ones and no arm can leave them out. They are not a leaked plugin.
    plugins = [p for p in init.get("plugins") or []
               if p.get("path") != "builtin"]
    wants_plugin = not (case["axis"] == "B" and arm == "no-skill")

    if wants_plugin:
        paths = [p.get("path") for p in plugins]
        if len(plugins) != 1 or paths != [str(REPO)]:
            problems.append(
                f"expected exactly this checkout as the only plugin, got {paths}")
    elif plugins:
        problems.append(f"the baseline arm loaded plugins: "
                        f"{[p.get('name') for p in plugins]}")

    # Every arm runs Bash in the sandbox, confined to the fixture. Read from
    # what the session reported, not from the settings file the harness
    # wrote: a renamed key or a dropped `--settings` file would otherwise
    # leave Bash unconfined, or refused, with nothing saying so.
    if init.get("sandbox_enabled") is not True:
        problems.append(
            f"the sandbox was off (sandbox_enabled: "
            f"{init.get('sandbox_enabled', 'not reported')}), so Bash was "
            f"not confined to the fixture")
    extra = init.get("additional_directories") or []
    if extra:
        problems.append(
            f"directories outside the fixture were granted: {extra}")
    return problems


def run_one(case: dict, arm: str, out: Path) -> dict:
    """Seed, spawn, capture. Returns this run's entry for `benchmark.json`."""
    out.mkdir(parents=True, exist_ok=True)
    fixture = out / "fixture"
    manifest = seed(fixture, variant_for(case, arm))

    settings_path = out / "settings.json"
    settings_path.write_text(json.dumps(run_settings()), encoding="utf-8")

    argv = command(case, arm, settings_path, manifest)
    transcript = out / "transcript.jsonl"
    # The agent's `tcw` reads no personal configuration either, so a person
    # running the harness cannot change what a stage prompt says to it, and it
    # is this checkout's `tcw`, found first on PATH.
    env = agent_env()
    tcw = spawned_tcw(env, fixture)
    started = time.monotonic()
    with transcript.open("w", encoding="utf-8") as stream:
        proc = subprocess.run(argv, cwd=str(fixture), stdout=stream,
                              stderr=subprocess.PIPE, text=True, encoding="utf-8",
                              stdin=subprocess.DEVNULL, env=env)
    elapsed = time.monotonic() - started

    result = {}
    for line in transcript.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event.get("type") == "result":
            result = event

    init = read_init(transcript)
    entry = {
        "case": case["id"],
        "axis": case["axis"],
        "arm": arm,
        "exit_status": proc.returncode,
        "wall_seconds": round(elapsed, 2),
        "duration_ms": result.get("duration_ms"),
        "cost_usd": result.get("total_cost_usd"),
        "num_turns": result.get("num_turns"),
        # A budget limit and a skill defect are different findings. Conflating
        # them reads the first as the second, so capped runs leave the pass-rate
        # denominator entirely.
        "capped": result.get("num_turns") is not None
                  and result["num_turns"] >= MAX_TURNS[case["axis"]],
        "fixture": str(fixture),
        "seeded_head": manifest["seeded_head"],
        "transcript": str(transcript),
        "prompt": prompt_for(case, manifest),
        "nonces": manifest["nonces"],
        "items": manifest["items"],
        "stage_items": manifest["stage_items"],
        "qa_scenarios": manifest.get("qa_scenarios", []),
        "plugin_version": (init.get("plugins") or [{}])[0].get("version"),
        "tcw": tcw,
        "isolation_problems": check_isolation(case, arm, init, tcw),
    }
    (out / "timing.json").write_text(json.dumps(entry, indent=1) + "\n", encoding="utf-8")
    if proc.stderr:
        (out / "stderr.txt").write_text(proc.stderr, encoding="utf-8")
    return entry


def aggregate(entries: list[dict]) -> dict:
    """Per-arm totals, with capped runs held out of the denominator.

    One run per case means no meaningful spread, so this reports raw counts
    rather than a variance field that would mean nothing.
    """
    arms: dict[str, dict] = {}
    for entry in entries:
        arm = arms.setdefault(entry["arm"], {
            "runs": 0, "capped": 0, "failed": 0,
            "cost_usd": 0.0, "wall_seconds": 0.0, "turns": 0})
        arm["runs"] += 1
        arm["capped"] += bool(entry["capped"])
        arm["failed"] += entry["exit_status"] != 0
        arm["cost_usd"] += entry.get("cost_usd") or 0.0
        arm["wall_seconds"] += entry.get("wall_seconds") or 0.0
        arm["turns"] += entry.get("num_turns") or 0
    for arm in arms.values():
        arm["graded"] = arm["runs"] - arm["capped"]
        arm["cost_usd"] = round(arm["cost_usd"], 4)
        arm["wall_seconds"] = round(arm["wall_seconds"], 2)
    return {"arms": arms, "runs": entries,
            "note": "One run per case: raw counts, no variance. Capped runs are "
                    "excluded from `graded` and are a separate finding from a "
                    "failure."}


def select(cases: list[dict], axis: str | None, case_ids: list[str] | None
           ) -> list[dict]:
    chosen = cases
    if axis:
        chosen = [c for c in chosen if c["axis"].lower() == axis.lower()]
    if case_ids:
        wanted = {c.upper() for c in case_ids}
        chosen = [c for c in chosen if c["id"].upper() in wanted]
    return chosen


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--axis", choices=["a", "b", "A", "B"])
    parser.add_argument("--case", action="append", dest="cases")
    parser.add_argument("--out", type=Path,
                        help="run directory (default: ./eval-runs/iteration-1)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print each arm's command line and fixture path, "
                             "and spawn nothing")
    args = parser.parse_args(argv)

    chosen = select(load_cases(), args.axis, args.cases)
    if not chosen:
        print("no cases matched", file=sys.stderr)
        return 1

    out_root = args.out or Path("eval-runs/iteration-1")

    # Checked for every arm before anything runs, so a misplaced bare fixture
    # stops the whole run rather than failing partway through a paid one.
    for case in chosen:
        for arm in case["arms"]:
            if variant_for(case, arm) != "bare":
                continue
            try:
                refuse_bare_inside_a_project(out_root / case["id"] / arm
                                             / "fixture")
            except ValueError as refusal:
                print(f"run_evals: {case['id']} [{arm}]: {refusal}",
                      file=sys.stderr)
                return 1

    if args.dry_run:
        settings = out_root / "<case>/<arm>/settings.json"
        print(f"isolation map: {len(isolation_map())} plugin keys, all false")
        for key in isolation_map():
            print(f"  {key}: false")
        print("sandbox: " + " ".join(f"{key}={str(value).lower()}"
                                     for key, value in SANDBOX.items())
              + "; no allow rules; your own Claude Code settings are not "
                "loaded")
        found = spawned_tcw(agent_env(), REPO.parent)
        print(f"agent's tcw: {found['path']}, {tcw_source(found)}"
              + ("" if found["imports_from"] == str(REPO)
                 else "  <- NOT this checkout"))
        for case in chosen:
            for arm in case["arms"]:
                out = out_root / case["id"] / arm
                stage = f"  stage: {case['stage']}" if case.get("stage") else ""
                print(f"\n{case['id']} [{arm}]  axis {case['axis']}  "
                      f"fixture: {variant_for(case, arm)}{stage}")
                print(f"  cwd:     {out / 'fixture'}")
                print(f"  command: {' '.join(command(case, arm, settings))}")
        return 0

    if not shutil.which("claude"):
        print("run_evals: `claude` is not on PATH", file=sys.stderr)
        return 1

    entries = []
    for case in chosen:
        for arm in case["arms"]:
            entry = run_one(case, arm, out_root / case["id"] / arm)
            entries.append(entry)
            flag = " CAPPED" if entry["capped"] else ""
            problems = entry["isolation_problems"]
            print(f"{case['id']} [{arm}] exit={entry['exit_status']} "
                  f"turns={entry['num_turns']}{flag}"
                  + (f" ISOLATION: {problems}" if problems else ""))

    benchmark = out_root / "benchmark.json"
    benchmark.write_text(json.dumps(aggregate(entries), indent=1) + "\n", encoding="utf-8")
    print(f"\nwrote {benchmark}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
