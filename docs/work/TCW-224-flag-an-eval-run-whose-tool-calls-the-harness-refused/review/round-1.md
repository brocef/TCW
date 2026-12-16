---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed.** A separate read-only reviewer agent (the `tcw:reviewer`
agent) that wrote none of the code, given the review stage's instructions to
load itself. It used the generic `tcw work stage prompt review`, because the
item-specific form needs Jira credentials, which this Windows machine does
not have, and read all 102 lines. The session that wrote the plan and code
wrote this round from its report; the session on the Mac that wrote the spec
ran criterion 8. The change reviewed is `fix/TCW-224` at `6e48a684`.

## Acceptance criteria

1. **Met.** `refused_calls` counts only `system` / `permission_denied`
   events, in stream order, each with exactly `tool`, `by`, `reason`,
   `input`. `test_refused_calls_are_recorded_in_stream_order` uses both A8
   shapes and an `init` event that must not count.
2. **Met.** `test_a_failed_command_is_not_a_refused_call`; a clean run's
   `grade_run` gives `[]`.
3. **Met.** `test_who_made_a_refused_call`, three ways.
4. **Met.** `test_a_refused_call_with_parts_missing`, six cases.
5. **Met.** Checked by test and by hand with a report holding ` CAPPED`, an
   unmechanized count, an `ISOLATION` line, a 150-character reason and input,
   a missing input and a JSON input: the summary ends
   `2/3 CAPPED +1 unmechanized REFUSED 3`, the refusals follow the
   `ISOLATION` line, the input line has a nine-space indent, both are cut to
   100 characters, and no input line is printed for a missing call. No
   `REFUSED` line without refusals.
6. **Met.** `test_grading_json_holds_refused_calls_uncut` (300 characters).
7. **Met.** `main`'s exit expression is unchanged; by hand with a stubbed
   `grade_run`, (0 refusals, 2/2) → 0, (0, 1/2) → 1, (1, 2/2) → 0,
   (1, 1/2) → 1; and the two exit-status tests.
8. **Met, on the Mac.** At `6e48a684`,
   `.venv/bin/python -m evals.grade /private/tmp/claude-501/s/041061960557/scratchpad/eval-A8`
   printed `A8 [control] 2/2 REFUSED 8` and `A8 [customized] 2/3 REFUSED 6`,
   14 `REFUSED Bash by subagent: …` lines in all, each followed by its
   command; `grading.json` holds 8 and 6 entries; the verdicts are as before
   (the customized arm's nonce assertion still fails: no implement round),
   exit 1 as before.
9. **Met.** `git diff main -- evals/run_evals.py` is empty.
10. **Met.** `AGENTS.md` ("Measuring the skill layer") and the changelog
    entry under `## Internal`.

Mutations in a scratch copy turned the tests red for: dropping the `subtype`
test, swapping the reason order, ignoring `parent_tool_use_id`, default JSON
separators, `REFUSED` before the unmechanized count, an eight-space input
indent, a 101-character cut.

## Records

`capabilities.yaml` declares no change; right, since `evals/` is
contributor tooling no record describes. `tcw validate`:
`0 errors, 0 warnings, 0 unresolved`.

## Before an accepted verdict

**The suite, as CI runs it.** Bare `pytest` on Windows 11 (pytest-xdist
`-n 8`, `PYTHONUTF8=1`): `597 failed, 9181 passed, 164 skipped, 16 errors`.
None is in `tests/test_eval_grading.py`, `tests/test_documentation_layout.py`
or `tests/test_plugin_manifests.py`; the only eval failures are two in
`tests/test_eval_runner.py`, which fail the same on `main`. Without UTF-8
mode, the implement round's comparison with `main` on the same machine shows
no new failure except this item's six `grade.main` tests erroring in the
seeded fixture's Windows encoding problem, which `main` has in 82 others. The
suite is not Windows-clean on `main` (TCW-207), so the literal rule is not
met on this machine; what is shown is that this change adds no failure of its
own.

**`documentation-sync`.** Any-Code-Change fires and is answered by the
changelog entry. Contributor-Workflow-Change does not fire
(`CONTRIBUTING.md` says nothing about grader output). No other entry fires.
Prettier 3.10.2 `--check` passes on the changed Markdown.

## Findings

1. Low: no test pins rule 4's order (refusals after the `ISOLATION` lines)
   or the 100-character cut on the input line; removing either survives the
   tests. The code is right (checked by hand).
2. Low, wording: `AGENTS.md` says each refusal is printed with "the command";
   a non-Bash call prints compact JSON, and a call missing from the stream
   prints no input line.
3. Info: `ensure_ascii=False` in the JSON input; a multi-line input prints
   across lines with only the first indented, as assertion evidence already
   does; a `tool_use` with no `id` would be filed under `None` (a malformed
   stream only).
