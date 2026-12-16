# Implement round 1

This item changes TCW's own code, so it was worked by hand in a git worktree
on branch `fix/TCW-224` with its own virtual environment, and the lifecycle
was not driven through the `tcw` CLI built from it. The spec was written on
macOS by the session that paused at plan; at the user's request a session on
Windows 11 took the item over and wrote the plan and the code.

## What was done, step by step

1. **Plan** (`c036592f`). Also added a note to the spec: Design rule 5's
   assumption that a hook's denial is recorded like a permission refusal is
   wrong for Claude Code 2.1.348 (below).
2. **Steps 1–2: `refused_calls`** (`b0caacf9`). Fixtures copied from the A8
   stream's shapes (`_denied`, `_subagent_bash`, `A8_REFUSED`, an `init`
   system event that is not a refusal) and
   `evals.grade.refused_calls(events)`, beside `_subagent_events`. Tests:
   `test_refused_calls_are_recorded_in_stream_order` (criterion 1),
   `test_a_failed_command_is_not_a_refused_call` (2),
   `test_who_made_a_refused_call` ×3 (3), and
   `test_a_refused_call_with_parts_missing` ×6 (4: no `tool_use`, `message`
   wins over `decision_reason`, `message` not a string, no reason at all, no
   `tool_name`, a non-Bash input as compact JSON); one helper,
   `_assert_refusal`, checks the exact key set in every one. Red first: all
   10 with `AttributeError: module 'evals.grade' has no attribute
   'refused_calls'`.
3. **Steps 3–4: the report, `grading.json` and the printed grade**
   (`f62d460d`). `grade_run` adds `refused_calls`; `main` ends the summary
   line with ` REFUSED <n>` and prints one `    REFUSED <tool> by <by>:
   <reason>` line per call, then its input line, each cut to 100 characters,
   after the `ISOLATION` lines and before the assertions. The exit
   expression is untouched. Tests: `test_grade_run_reports_refused_calls`,
   `test_grading_json_holds_refused_calls_uncut` (6),
   `test_a_run_with_refused_calls_is_flagged_and_listed` (5),
   `test_a_run_without_refused_calls_prints_no_refused_line` (5),
   `test_refused_calls_do_not_change_the_exit_status` and
   `test_refused_calls_do_not_hide_a_failed_assertion` (7). Red first: three
   with `KeyError: 'refused_calls'` and the summary line lacking
   ` REFUSED 2`; the other three guard behaviour that must not change, so
   they passed before the code and were mutation-checked instead.
4. **Step 5: documentation** (`0df5752f`): a paragraph in `AGENTS.md`'s
   "Measuring the skill layer" and the changelog entry.

### Mutation checks (each in turn, restored after; why each went red was read)

| Mutation | Went red |
| --- | --- |
| drop the `subtype` test | stream-order (an `init` counted) and failed-command tests |
| `by` always `main session` | stream-order, `by` agent_id and parent cases |
| ignore `parent_tool_use_id` | `by` parent case |
| `decision_reason` before `message` | "message wins" |
| JSON with default separators | "not Bash" |
| no `?` for a missing tool name | "no tool_name" |
| a missing call shown as `"null"` | "no tool_use" |
| `main` exits 1 when there are refusals | exit-status test |
| `main` exits 0 whenever there are refusals | "do not hide a failed assertion" (`[0, 1] != [1, 1]`) |
| refusals not printed | flagged-and-listed, uncut (prefix not in output) |
| printed uncut | flagged-and-listed, uncut |
| `grade_run` reports `[]` | grade_run, flagged-and-listed, uncut |

Two tests were strengthened before this table, because a mutation would have
passed them: the streams gained a non-refusal `system` event, and a case
where `message` and `decision_reason` differ.

## Test results, from commands run just now (Windows 11)

- `PYTHONUTF8=1 pytest -q -p no:cacheprovider -n 6 tests/test_eval_grading.py tests/test_eval_runner.py tests/test_documentation_layout.py`:
  `2 failed, 168 passed`. The two failures,
  `test_the_spawned_tcw_is_traced_to_its_source_tree` and
  `test_a_tcw_from_elsewhere_is_an_isolation_problem`, fail on `main` too.
- The whole suite, bare `pytest` with `-n 10 --continue-on-collection-errors`:
  `609 failed, 9093 passed, 164 skipped, 96 errors`. Against `main`'s run on
  the same machine (`610 failed, 9080 passed, 164 skipped, 84 errors`), the
  only new entries are this item's 6 `grade.main` tests, which error at the
  seeded fixture's setup with `tcw work advance ... exited 3`, as 82 tests
  already do on `main`: the fixture writes files in the locale's encoding on
  Windows (TCW-207). Run with `PYTHONUTF8=1`, all 6 pass (above). CI's Linux
  run is where they run unaided.
- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`.
- Criterion 9: `git diff main -- evals/run_evals.py` is empty.

## Not done

- **Criterion 8, re-grading the real A8 run: not run.** The folder exists
  only on the Mac that ran it; this machine is Windows. It costs nothing and
  is QA scenario 1.

## What the plan or spec got wrong

- **The spec**, Design rule 5: a `PreToolUse` hook's denial is not recorded
  as `permission_denied`. Observed on Windows with Claude Code 2.1.348 and
  TCW's own `stage_prompt_guard`: the stream holds only a `tool_result`
  marked `is_error` beginning `PreToolUse:Bash hook error:`. Recorded in the
  spec's Notes and in `refused_calls`'s docstring; the decision in rule 5
  stands on its other reasons.
- **The plan**, step 2's mutation list: dropping the `subtype` test would
  have passed both planned tests, since their streams held no other system
  event; and swapping the reason order would have passed because no case had
  both strings differ. Both tests were strengthened (above).
- **The plan**, step 4: the exit-status check became two tests
  (`..._do_not_change_the_exit_status` and `..._do_not_hide_a_failed_assertion`),
  because the failing run needs a fixture copy without a qa round.
- **The plan** said to run this file's tests with `PYTHONUTF8=1` on Windows;
  the bare suite run shows exactly why.

## Records changed

None: `capabilities.yaml` declares no change (the eval grader is
contributor tooling).

## Rejections answered

None; this is the first round.
