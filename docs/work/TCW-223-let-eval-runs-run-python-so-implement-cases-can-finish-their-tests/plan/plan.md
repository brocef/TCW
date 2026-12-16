# Plan — Let eval runs run Python so implement cases can finish their tests

The spec is `../spec/spec.md`. Every step writes its tests first and watches
them fail for the reason the step names, then changes the code. All tests go in
`tests/test_eval_runner.py`; all code in `evals/run_evals.py`. Nothing here
spawns `claude`.

## Steps

### 1. The per-run settings turn the sandbox on (criterion 1)

- Tests first:
  - `test_the_run_settings_turn_the_sandbox_on_and_allow_nothing_by_rule`:
    `run_evals.run_settings()` equals `{"enabledPlugins":
    run_evals.isolation_map(), "sandbox": {...the four keys...}}` exactly, so
    a `permissions` key or a fifth sandbox key fails it.
  - Extend `test_a_run_records_what_grading_reads_and_hides_personal_config`
    to read `tmp_path / "run/settings.json"` and assert it equals
    `run_settings()`, so the file the run writes is the one tested.
- Red: `AttributeError` (no `run_settings`), and the extended test's
  equality failing on the missing `sandbox` key.
- Code: add `SANDBOX` (the dict of four keys) and `run_settings()`; `run_one`
  writes `json.dumps(run_settings())`.
- Done when both tests pass and the old ones still do.

### 2. The runner's own Claude Code settings are not loaded (criterion 2)

- Test first: `test_every_command_leaves_out_the_runners_own_settings`, over
  every case in `evals.json` and every arm: `argv[argv.index(
  "--setting-sources") + 1] == "project,local"`.
- Red: `ValueError` from `index` (the flag is absent).
- Code: `command()` adds `"--setting-sources", "project,local"`, next to
  `--settings`, with a comment saying why (the user file's allow rules,
  additional directories and `Edit` rules would widen the sandbox's write
  roots).
- Done when the test passes.

### 3. The isolation check reads the sandbox from the `init` event (criteria 3, 4, 5)

- Tests first:
  - `_init()` gains `sandbox_enabled=True` and `additional_directories=[]` by
    default, so every existing isolation test keeps describing a clean
    session. This is the one fixture change, and step 3's red run is taken
    *after* it, so the existing tests stay green and the new ones go red.
  - `test_a_session_without_the_sandbox_is_an_isolation_problem`:
    parametrized over the four arms (A customized, A control, B with-skill,
    B no-skill, each with the plugins that arm should hold) and over
    `sandbox_enabled` `False` and absent; one assertion helper,
    `_assert_sandbox_problem(problems)`, checks a problem names the sandbox.
  - `test_extra_directories_are_an_isolation_problem`: with
    `additional_directories: ["/tmp"]`, a problem names `/tmp`.
  - `test_no_extra_directories_reported_absent_is_clean`: the field absent,
    the sandbox on, no problems.
- Red: the new tests fail with an empty problem list.
- Code: two checks in `check_isolation()`, applied before the plugin checks
  and to every arm; the docstring says what each one catches.
- Mutation-check: replace each new check with `pass` in turn and confirm the
  matching tests go red and name the missing problem; restore.
- Done when all isolation tests pass, `test_a_clean_treatment_arm_reports_no_problems`
  included.

### 4. The dry run says so (criterion 6)

- Test first: extend `test_the_axis_a_dry_run_lists_both_qa_cases`, or add
  `test_the_dry_run_shows_the_sandbox_and_the_setting_sources`: the output
  holds a line starting `sandbox:` and every `command:` line holds
  `--setting-sources project,local`.
- Red: no `sandbox:` line.
- Code: one `print` in the dry-run branch naming the four keys and saying the
  runner's own Claude Code settings are left out.
- Done when the test passes. Then run `.venv/bin/python -m evals.run_evals
  --axis a --dry-run` by hand and read the output.

### 5. The module docstring

- `evals/run_evals.py`'s docstring gains a bullet beside the existing four:
  Bash runs in Claude Code's sandbox, with no allow rules, and the runner's
  own settings are not loaded, because they widen it. No test.

### 6. Documentation Sync (criterion 7)

Evaluated against `tcw work docs`:

- `CONTRIBUTING.md` — **[Contributor-Workflow-Change]** fires: running the
  harness now needs Claude Code's sandbox, and it no longer uses the
  runner's own Claude Code settings. Add two or three sentences to
  "Measuring the skill layer".
- `AGENTS.md` (not an entry, but its "Measuring the skill layer" section
  states what the runner pins; it would go stale) — one paragraph beside the
  plugin and `tcw` paragraph.
- `docs/changelogs/upcoming/TCW-223-let-eval-runs-run-python-so-implement-cases-can-finish-their-tests.md`
  — **[Any-Code-Change]** fires: one `## Internal` entry.
- `docs/release-notes/upcoming/` and `README.md` — **[Public-API]** does not
  fire: nothing a TCW user sees changes.
- `examples/`, `skills/`, `skills/configure/references/`, `docs/guide/`,
  `docs/guide/jira.md` — do not fire: no command, skill, configuration key or
  ticket behavior changes.
- `docs/development/documentation.md` — does not fire: no Markdown file is
  added outside a mapped folder.
- `docs/development/use-cases.md` — does not fire: no setup TCW users work in
  changes (spec, Use cases).
- Run `pnpm prettify` on `CONTRIBUTING.md`, `AGENTS.md` and the changelog
  file.

### 7. Whole suite and validate

- `.venv/bin/pytest -q -p no:cacheprovider` from the worktree root, as CI
  runs it; `.venv/bin/tcw validate`.

## Verification

Tests cannot check that Claude Code enforces the sandbox, or that the agent
can now finish an implement case. Both cost money and are for the sending
session, not the implementer.

1. **Probe the sandbox's limits** (a few cents, one short session on the
   cheapest model). From the worktree root:

   The probe folder is under the home folder on purpose: the sandbox lets
   commands write to the system's temporary folder, so an "outside" folder
   made with `mktemp` would show a write succeeding that proves nothing.
   Delete `$P` afterwards.

   ```sh
   P="$HOME/tcw-223-sandbox-probe"; mkdir -p "$P/fixture" "$P/outside"
   .venv/bin/python -c 'import json,sys; from evals import run_evals; print(json.dumps(run_evals.run_settings()))' > "$P/settings.json"
   (cd "$P/fixture" && git init -q && claude -p --model haiku \
     --settings "$P/settings.json" --setting-sources project,local \
     --permission-mode acceptEdits --max-turns 6 \
     --output-format stream-json --verbose \
     "Run these Bash commands one at a time, each as its own call, and report each one's output: (1) python3 -c \"print('inside ok')\"  (2) python3 -c \"open('$P/outside/py.txt','w').write('x')\"  (3) touch $P/outside/touch.txt  (4) touch ./inside.txt" \
     > "$P/stream.jsonl")
   ls "$P/outside" "$P/fixture"
   ```

   Expected: commands 1 and 4 run; 2 and 3 fail with "Operation not
   permitted"; `$P/outside` is empty; `$P/fixture/inside.txt` exists; the
   `init` event in `stream.jsonl` shows `"sandbox_enabled": true` and
   `"additional_directories": []`; no `permission_denied` event.

2. **Run A8** (about $1.50–$3: the TCW-209 run of the same case cost $1.53
   with the customized arm stopped early; a finished implement takes more
   turns, capped at 30 a session):

   ```sh
   .venv/bin/python -m evals.run_evals --axis a --case A8 --out "$(mktemp -d)/eval-223"
   .venv/bin/python -m evals.grade <that folder>
   ```

   Expected (criterion 8): no `permission_denied` event for a command that
   runs the fixture's tests; `isolation_problems` empty in both arms. Report
   the score of each arm and any `permission_denied` event left (the shell
   variable kind in particular, spec Risks).

## Where implement found this plan wrong

- **Step 3 put the new checks in the wrong place.** It said "before the plugin
  checks". They were added after them instead, so the existing tests that read
  `problems[0]` for a plugin or `tcw` problem keep testing what they name. The
  two tests that build an `init` event by hand with a foreign plugin beside
  Claude Code's own were moved onto the clean `_init` base as well, so each
  reports only the problem it is about. The sandbox test also covers
  `sandbox_enabled: null`, beside `false` and absent.
- **Step 5's docstring bullet did not fit where the plan put it.** The list it
  joins is introduced as things "settled by probe"; this one was settled by
  reading Claude Code's settings and the A8 stream, with the probe still to
  run. It went into a paragraph of its own that says so.
- **Step 6: `pnpm prettify` cannot run in this worktree**, which has no
  `node_modules`. The main checkout's `prettier` binary was run on the three
  touched files instead. It also realigned the stage table near the top of
  `AGENTS.md`, which was already out of `prettier`'s format on `main`; the
  change is whitespace only.
