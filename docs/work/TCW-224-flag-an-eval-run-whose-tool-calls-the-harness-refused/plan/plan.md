# Plan — Flag an eval run whose tool calls the harness refused

The spec is `../spec/spec.md`. Every step writes its tests first and watches
them fail for the reason the step names, then changes the code. All tests go
in `tests/test_eval_grading.py`; all code in `evals/grade.py`.
`evals/run_evals.py` is not opened for writing (criterion 9). Nothing here
spawns `claude` or costs money.

On Windows, `tests/test_eval_grading.py`'s seeded fixtures error unless Python
runs in UTF-8 mode (the fixture writes files in the locale's encoding; a
TCW-207 problem, present on `main`). Run this file's tests with
`PYTHONUTF8=1` on Windows; CI's Linux needs nothing.

## Steps

### 1. Fixtures copied from the real stream

- In `tests/test_eval_grading.py`, beside `DENIED` (the existing bare
  refusal), add:
  - `_denied(id, *, agent=True, reason_type="other", message=..., decision_reason=...)`,
    building a `permission_denied` system event in the shape the spec quotes
    (`tool_name`, `tool_use_id`, `agent_id` when `agent`, `decision_reason_type`,
    `decision_reason` unless the type is `subcommandResults`, `message`).
  - `A8_REFUSAL` (type `other`, `decision_reason` "This command requires
    approval") and `A8_SUBCOMMAND_REFUSAL` (type `subcommandResults`, no
    `decision_reason`, `message` "This Bash command contains multiple
    operations. The following part requires approval: …"), each with its
    `tool_use` (through the existing `_bash`, with a `parent_tool_use_id` set
    on the event, as a subagent's are) and its `tool_result` marked
    `is_error` (through the existing `_result`).
- No test yet; this step adds data only. Done when the file still imports and
  its existing tests still pass.

### 2. `refused_calls(events)` (criteria 1–4)

- Tests first, each calling `grade.refused_calls(events)`:
  - `test_refused_calls_are_recorded_in_stream_order` (criterion 1): the two
    A8 refusals give two entries, in order, each with exactly the keys
    `tool`, `by`, `reason`, `input`, and the values rule 2 gives (the
    `subcommandResults` one takes its `reason` from `message`).
  - `test_a_failed_command_is_not_a_refused_call` (criterion 2): a stream
    with a `tool_result` marked `is_error` and no refusal gives `[]`.
  - `test_who_made_a_refused_call` (criterion 3), parametrized three ways:
    `agent_id` present → `"subagent"`; no `agent_id` but the `tool_use` sits
    in an event with `parent_tool_use_id` → `"subagent"`; neither →
    `"main session"`.
  - `test_a_refused_call_with_parts_missing` (criterion 4), parametrized:
    no matching `tool_use` → `input is None`; `message` not a string →
    `reason` is `decision_reason`; neither string → `""`; no `tool_name` →
    `"?"`; a non-`Bash` `tool_use` (`Write`, input
    `{"file_path": "x", "content": "y"}`) → `input` is
    `json.dumps(input, separators=(",", ":"))`.
  - One assertion helper, `_assert_refusal(entry, tool, by, reason, input)`,
    checks the exact key set and the values, so every test asserts the shape
    the same way.
- Red: `AttributeError: module 'evals.grade' has no attribute 'refused_calls'`.
- Code: in `evals/grade.py`, beside `_subagent_events`, add
  `refused_calls(events: list[dict]) -> list[dict]`. It first maps each
  `tool_use` block's id to `(input, parent_tool_use_id of its event)` by
  walking `_content` of every event, then walks the events for
  `type == "system"` and `subtype == "permission_denied"` and builds each
  entry by rule 2. Docstring: what counts, and that it never decides a
  verdict.
- Mutation-check, reading why each goes red: drop the `subtype` test (the
  `is_error` test goes red only if a matching event is counted — so also
  check the A8 test's count); return `"main session"` always (the `by` cases
  go red); swap the `message`/`decision_reason` order (the fallback case goes
  red); `json.dumps` with default separators (the JSON case goes red).
  Restore after each.
- Done when the new tests pass and the file's existing tests still do.

### 3. `grade_run` and `grading.json` carry the list (criteria 3 of the design, 6)

- Tests first:
  - `test_grade_run_reports_refused_calls`: a run directory built with the
    existing `_run_dir` (fixture `control`, case A6, `GOOD_QA` written, the
    `_ran_qa_prompt` events plus the two A8 refusals with their tool calls)
    has `report["refused_calls"]` equal to `grade.refused_calls(events)`; and
    the same run without the refusals has `[]`.
  - `test_grading_json_holds_refused_calls_uncut`: with a refusal whose
    `message` is 300 characters, `grade.main([run_dir])` writes
    `grading.json` whose run entry's `refused_calls[0]["reason"]` is the
    whole 300 characters.
- Red: `KeyError: 'refused_calls'`.
- Code: `grade_run` adds `"refused_calls": refused_calls(run["events"])` to
  its result, after `isolation_problems`.
- Done when both pass.

### 4. Printing, and the exit status unchanged (criteria 5, 7)

- Tests first, through `grade.main` and `capsys`:
  - `test_a_run_with_refused_calls_is_flagged_and_listed` (criterion 5):
    the summary line ends ` REFUSED 2`; next come
    `    REFUSED Bash by subagent: This command requires approval`, its input
    line (nine spaces, then the command), and the `subcommandResults` one
    with its reason cut to 100 characters; all before the first
    `    pass ` / `    FAIL ` line.
  - `test_a_run_without_refused_calls_prints_no_refused_line`
    (criterion 5): no output line contains `REFUSED`.
  - `test_refused_calls_do_not_change_the_exit_status` (criterion 7): the A6
    run with `GOOD_QA` and refusals returns 0; with no round written (so an
    assertion fails) and refusals, returns 1 — the same as each returns
    without refusals, checked in the same test.
- Red: no ` REFUSED` in the output.
- Code: in `main`, append ` REFUSED <n>` to the summary line when the list is
  non-empty (after ` CAPPED` and the unmechanized count); after the
  `ISOLATION` lines print each refusal and, when `input` is not None, its
  input line, each cut to 100 characters. The exit expression is not
  touched.
- Mutation-check: make `main` return 1 when there are refusals (the exit test
  goes red); print the refusals after the assertions (the order assertion
  goes red).
- Done when all pass.

### 5. Documentation (criterion 10) — the Documentation Sync block

Evaluated against the entries `tcw work docs` prints:

- `docs/changelogs/upcoming/TCW-224-flag-an-eval-run-whose-tool-calls-the-harness-refused.md`
  **[Any-Code-Change] fires**: a `## Internal` entry naming `refused_calls`,
  the ` REFUSED <n>` flag and lines, and that the exit status is unchanged.
- `AGENTS.md` (which `CLAUDE.md` links to) "Measuring the skill layer": one
  short paragraph saying the grader lists the calls Claude Code refused for
  each run, and that they do not change its exit status. Required by
  criterion 10; it is the agent guide, not a documentation entry.
- `CONTRIBUTING.md` **[Contributor-Workflow-Change] does not fire**: its eval
  section names no grading output, and how to run or read the harness does
  not change.
- Every other entry (README, release notes, guides, Jira guide, examples,
  skills, configuration references, use cases, documentation layout) does
  not fire: nothing a TCW user installs or runs changes, and no Markdown file
  goes anywhere new.
- Run `prettier@3.10.2 --check` on the touched Markdown files.

### 6. Whole suite and validation

- Bare `pytest` from the worktree root, as CI runs it. On Windows the suite
  is not clean on `main` (TCW-207), so compare its failures with `main`'s at
  the same base: no failure may be new.
- `tcw validate`: 0 errors.
- `git diff main -- evals/run_evals.py` is empty (criterion 9).

## Verification (what the tests cannot check)

- **Criterion 8, the real A8 run.** Re-grade the TCW-209 A8 run folder with
  `python -m evals.grade <eval-A8 folder>` and quote the output in the
  implement round: expected ` REFUSED 6` on the customized arm and
  ` REFUSED 8` on the control, verdicts 2/3 and 2/2 unchanged. The folder is
  on the Mac that ran it (`/private/tmp/claude-501/.../eval-A8`), not on the
  Windows machine this plan is being carried out on, so if implement runs
  here it records criterion 8 as not run and the reason, and it becomes QA
  scenario 1, to run on that Mac. It costs nothing.

## Where planning found the spec wrong

- Design rule 5's last bullet assumes a `PreToolUse` hook's denial "may well
  be recorded the same way" as a permission refusal. It is not, in Claude
  Code 2.1.348: a headless session with TCW's own `stage_prompt_guard` loaded
  denied `tcw work stage prompt inbox | head -5` (Windows, 2026-12-16), and
  its stream holds no `permission_denied` event; the denial appears only as a
  `tool_result` marked `is_error` whose text begins
  `PreToolUse:Bash hook error:`. So hook denials are not counted by rule 1
  and the grader will not list them. Rule 5's decision (refusals never change
  the exit status) still stands on its other three reasons. The spec's Notes
  record this.

## Dependencies

None blocking. TCW-223 changes `evals/run_evals.py`, AGENTS.md and
CONTRIBUTING.md; this item changes neither the runner nor CONTRIBUTING.md.
Whichever merges into `main` second resolves AGENTS.md's "Measuring the
skill layer" section, where both add a paragraph.
