# Spec — Flag an eval run whose tool calls the harness refused

## Capability changes

None. The eval harness under `evals/` is this repository's own measuring
tool: it is not installed with `tcw`, no capability or taxonomy record
describes it (`tcw capabilities list` and `tcw taxonomy list` name nothing
about evals or grading), and no command, file or text that TCW ships changes.
`capabilities.yaml` is written with empty lists.

## Problem

When Claude Code refuses a tool call in a headless run, the stream records a
`system` event with subtype `permission_denied`. The real A8 run from TCW-209
(`eval-A8/A8/customized/transcript.jsonl`, outside the repository) holds six
of them, and its control arm eight, all `Bash` calls made by a subagent. One
of them, verbatim apart from the ids:

```json
{"type": "system", "subtype": "permission_denied", "tool_name": "Bash",
 "tool_use_id": "toolu_…", "agent_id": "a93d…", "decision_reason_type": "other",
 "decision_reason": "This command requires approval",
 "message": "This command requires approval", "uuid": "…", "session_id": "…"}
```

A refusal whose `decision_reason_type` is `subcommandResults` has no
`decision_reason` key at all; its `message` reads "This Bash command contains
multiple operations. The following part requires approval: …". Each refused
call also has its `tool_use` block earlier in the stream, with the same id,
and a `tool_result` marked `is_error: true` whose text is the same message.

Today nothing reports these events:

- `evals/grade.py:85-95` (`_content`) reads past them, so the grader no
  longer crashes on them (TCW-209), and every reader of the stream goes
  through it.
- `evals/grade.py:750-798` (`grade_run`) builds a run's report from its
  assertions and from `timing.json`'s `capped` and `isolation_problems`; it
  says nothing about refused calls.
- `evals/grade.py:801-834` (`main`) prints, for each run, its summary line,
  its `ISOLATION` lines (`:820-821`) and its assertions, and exits 1 when an
  assertion failed or a run has an isolation problem (`:833-834`).
- `evals/run_evals.py:213-272` (`run_one`) reads only the stream's `result`
  and `init` events, and writes `isolation_problems` from `check_isolation`
  (`:180-210`).

So in A8 the customized arm grades 2/3, failing `nonce_in_artifact`, and the
cause — the subagent was refused every attempt to run Python, so it could not
finish the change — was found only by reading the raw stream by hand (TCW-209
review round 1, finding 9).

**Sweep.** Every file in the repository that reads a Claude Code stream was
checked: `grep -rln "transcript\|jsonl\|stream-json" --include=*.py` names
`evals/grade.py` and `evals/run_evals.py` as the only readers outside tests
(the other matches in `tests/` and one item's `resources/` scripts do not read
an agent's stream). `evals/coverage.py` reads only `evals.json`. So the grader
is the one place to report from.

## Goals

1. For every run it grades, the grader reports each refused tool call: which
   tool, whether a subagent or the main session made it, the refusal's text,
   and the call's input.
2. A reader of the printed grade sees on a run's summary line that calls were
   refused, and how many, without opening the stream.
3. `grading.json` carries the same list, so a script reading results can
   tell a run with refusals from one without.

## Non-goals

- Changing what the harness permits. Letting eval runs run Python is TCW-223;
  this item changes no permission, no `settings.json` and no `claude` command
  line, and does not touch `evals/run_evals.py`.
- Deciding whether a refusal caused an assertion's failure. The report puts
  the refusals beside the verdicts; it does not reattribute any verdict.
- Recording refusals in `timing.json` (the request said "perhaps"). See
  Design, rule 6.
- Reporting anything else in the stream as a harness problem, such as a
  failed command (`is_error` on a `tool_result` without a refusal) or a hook's
  output.

## Design

The grader reads refusals from the run's transcript, which it already loads
(`grade_run`, `evals/grade.py:758`), through a new function beside the other
stream readers. Numbered rules:

1. **What counts.** One refused call is one stream event whose `type` is
   `"system"` and whose `subtype` is `"permission_denied"`. Nothing else
   counts: a `tool_result` marked `is_error` is a command that failed, and
   is the agent's own business.
2. **What is recorded for each.** A dictionary with four keys, in stream
   order:
   - `tool`: the event's `tool_name`, or `"?"` when it has none;
   - `by`: `"subagent"` when the event carries an `agent_id`, or when the
     `tool_use` block with the event's `tool_use_id` sits in an event with a
     non-null `parent_tool_use_id` (the grader's existing test for a
     subagent's events, `_subagent_events`, `evals/grade.py:167-171`);
     `"main session"` otherwise;
   - `reason`: the event's `message` when it is a string; otherwise its
     `decision_reason` when that is a string; otherwise `""`;
   - `input`: the input of the `tool_use` block with the same id — its
     `command` when that is a string (a `Bash` call), otherwise the whole
     input as compact JSON — or `null` when no such block is in the stream.
3. **The report.** Each run's entry in `grade_run`'s result, and so in
   `grading.json`, gains `refused_calls`, that list; an empty list when
   there were none.
4. **What is printed.** When a run has refused calls, its summary line ends
   with ` REFUSED <n>` (after ` CAPPED` and the unmechanized count, when
   those are printed), and after its `ISOLATION` lines and before its
   assertions comes one line per refusal:
   `    REFUSED <tool> by <by>: <reason>`, followed, when the input is known,
   by `         <input>` (the same nine-space indent the assertions'
   evidence uses). Reason and input are cut to 100 characters each when
   printed; `grading.json` keeps them whole. A run without refusals prints
   exactly what it prints today.
5. **The exit status does not change.** Refused calls never change a run's
   `passed`, `graded`, or the grader's exit status. The reasons:
   - The control arm of the real A8 run had eight refused calls and passed
     2/2: its subagent worked around them. Failing it would report as broken
     a run whose every assertion held.
   - When a refusal does cost an assertion, that assertion has already
     failed and the grader already exits 1; failing the run again adds
     nothing but a second reason, which the printed list already gives.
   - An isolation problem fails a run because every number in it measured
     the wrong code. A refusal leaves the run measuring the right code; it
     tells the reader why one number may be low.
   - A refusal is not always the harness's fault. A `PreToolUse` hook that
     denies a call — TCW's own `stage_prompt_guard` denies a shortened stage
     prompt — may well be recorded the same way (an assumption: no stream of
     a hook denial has been captured), and there the refusal is the product
     working. Showing the refusal with its reason lets the reader tell which;
     failing the run would treat both as defects.
6. **Grader only.** The runner and `timing.json` are not changed. The
   transcript is already the grader's input, so computing refusals there
   covers every run folder that exists, including those written before this
   change, and re-grading one shows its refusals without re-running it. It
   also keeps this item out of `evals/run_evals.py`, which TCW-223 is
   changing at the same time.

## Abstraction litmus test

No new operation. The change is inside the eval harness, which reads a
Claude Code stream and a fixture; it adds no operation to the model or the
backend interface, and reaches no backend.

## Use cases

None of UC-1 to UC-8 or S-1 to S-12 is touched: the eval harness runs only in
this repository, on fixtures it seeds, and is not shipped. The checklist:

1. Where does it look for things? Only in the run folder it is given.
2. Whose things does it touch? It writes only `grading.json` in that folder,
   as it does today.
3. Does it read across projects? No.
4. Which backends? Neither; it reads no store.
5. Who is it for? A person reading eval results; it assumes nothing about
   who is present.
6. Which harness? It reads Claude Code's stream format, which is the only
   harness the eval runner starts (`evals/run_evals.py:103-115`). Nothing
   any harness needs at run time depends on it.
7. What if it stops halfway? Grading is read-only apart from `grading.json`,
   written last, as today.
8. What about the single project? No cost: TCW users never run it.
9. Older or newer TCW? `grading.json` gains a key; nothing reads that file
   but people and their scripts.
10. Does it test the setup it claims? The tests use events copied from the
    real A8 stream, and the real A8 folder is re-graded by hand.

## Acceptance criteria

1. **Counted and recorded.** A run whose transcript holds the refusal events
   of rule 1 has `refused_calls` with one entry per event, in stream order,
   each with exactly the keys `tool`, `by`, `reason`, `input` filled as rule 2
   says. Checked with fixtures copied from the A8 stream: one refusal with a
   `decision_reason`, one of type `subcommandResults` without one.
2. **Nothing else counted.** A run with no refusal events has
   `refused_calls == []`, including one whose stream has a `tool_result`
   marked `is_error`.
3. **Who made it.** `by` is `"subagent"` for an event with an `agent_id`; for
   an event without one whose `tool_use` sits in an event with a
   `parent_tool_use_id`; and `"main session"` for an event with neither.
4. **Missing parts.** An event whose `tool_use_id` matches no `tool_use` in
   the stream gets `input: null`; one whose `message` is not a string gets
   its `decision_reason`; one with neither gets `""`; one without
   `tool_name` gets `"?"`. A non-`Bash` input is recorded as compact JSON.
5. **Printed.** For a run with refusals, `python -m evals.grade <folder>`
   prints the summary line ending ` REFUSED <n>`, one
   `    REFUSED <tool> by <by>: <reason>` line per refusal, each followed by
   its input line when the input is known, all before the first assertion
   line. A run without refusals prints no line containing `REFUSED`.
6. **In `grading.json`.** The file `main` writes holds each run's
   `refused_calls`, uncut.
7. **Exit status unchanged.** `grade.main` returns 0 for a run whose
   assertions all pass although it has refused calls, and 1 for a run with
   refused calls and a failed assertion, as it would without them.
8. **The real run.** Re-grading the TCW-209 A8 run folder (outside the
   repository) prints ` REFUSED 6` for the customized arm and ` REFUSED 8`
   for the control arm, with their verdicts unchanged (2/3 and 2/2). This one
   is checked by hand at implement and its output quoted in the implement
   round, because the folder is not in the repository.
9. **The runner untouched.** `git diff b701928d -- evals/run_evals.py` is
   empty at the end of implement.
10. **Documented.** AGENTS.md's "Measuring the skill layer" section says that
    the grader lists refused calls and that they do not change its exit
    status; a changelog entry is in `docs/changelogs/upcoming/`.

### Coverage

The Design section numbers six rules. Test names are those the plan will
give; each cell names the criterion's check for that rule, or `n/a` with the
line that makes it so.

| #   | rule 1 (what counts) | rule 2 (fields) | rule 3 (report) | rule 4 (printed) | rule 5 (exit) | rule 6 (grader only) |
| --- | -------------------- | --------------- | --------------- | ---------------- | ------------- | -------------------- |
| 1   | refusal events counted, A8 shapes | all four keys, A8 shapes | `grade_run` result carries it | n/a: AC 5 owns printing (`grade.py:801`) | n/a: AC 7 owns it | n/a: AC 9 owns it |
| 2   | `is_error` result not counted | n/a: no entries to fill | empty list present | n/a: AC 5 covers the no-refusal print | n/a: AC 7 | n/a: AC 9 |
| 3   | n/a: AC 1 | `by` three ways | n/a: AC 1 | n/a: AC 5 | n/a: AC 7 | n/a: AC 9 |
| 4   | n/a: AC 1 | missing id, reason fallbacks, tool, JSON input | n/a: AC 1 | n/a: AC 5 | n/a: AC 7 | n/a: AC 9 |
| 5   | n/a: AC 1 | n/a: AC 1 | n/a: AC 6 | summary flag, per-call lines, order, none when absent | n/a: AC 7 | n/a: AC 9 |
| 6   | n/a: AC 1 | n/a: AC 1 | `grading.json` holds the list uncut | n/a: AC 5 | n/a: AC 7 | n/a: AC 9 |
| 7   | n/a: AC 1 | n/a: AC 1 | n/a: AC 6 | n/a: AC 5 | 0 when passing, 1 when an assertion fails | n/a: AC 9 |
| 8   | real stream, by hand | real stream, by hand | real stream, by hand | real stream, by hand | verdicts unchanged, by hand | re-grading an old folder, by hand |
| 9   | n/a | n/a | n/a | n/a | n/a | `git diff` empty |
| 10  | n/a: documentation | n/a | n/a | n/a | n/a | n/a |

## Risks

- **The event's shape changes.** Claude Code's stream format is not a
  published contract; the field names here are read from version 2.1.348's
  output in the A8 run. Every field is read defensively (rule 2's fallbacks),
  so a renamed field degrades one column of the report to `"?"`, `""` or
  `null` rather than crashing the grader. A renamed `subtype` would silently
  report nothing; the tests pin today's shape so that is at least visible as
  a fixture to update.
- **A main-session refusal's shape is assumed.** Only subagent refusals have
  been captured, and each carries an `agent_id`. A main-session refusal is
  assumed to carry none; if it does carry one, rule 2 reports it as a
  subagent's. Checking the `tool_use`'s `parent_tool_use_id` as well means a
  subagent's refusal is still reported as one if a later version drops
  `agent_id`. A wrong `by` misleads less than a missing refusal.
- **A reader takes "REFUSED" as "the harness's fault".** Rule 5 explains why
  it may not be; the printed reason is what tells them apart.
- **Merge with TCW-223.** Both items touch the eval harness. This one changes
  only `evals/grade.py`, its tests and documentation, so the two should merge
  without conflict in code; AGENTS.md's "Measuring the skill layer" section
  may be edited by both, and the second merge resolves it.

## Notes

The note that handed this item over said the A8 customized stream holds four
refusals; it holds six (`grep -c permission_denied` gives 6, and 8 for the
control arm).

Found at plan (2026-12-16): Design rule 5's assumption about hook denials is
wrong for Claude Code 2.1.348. A `PreToolUse` hook's denial (TCW's own
`stage_prompt_guard`, in a headless session) leaves no `permission_denied`
event; it appears only as a `tool_result` marked `is_error` whose text begins
`PreToolUse:Bash hook error:`. Rule 1 therefore does not count hook denials,
which is what rule 1 already says; rule 5's decision stands on its other
reasons.

Found at review round 2 (2026-12-16): criterion 9 no longer holds as written.
`evals/run_evals.py` differs from `b701928d` for two reasons, neither of them
this item's own change. First, `fix/TCW-223` was merged into this branch, to
resolve the two branches' overlap in `AGENTS.md`, and it changes the runner.
Second, at the user's request, this branch also fixes pre-existing Windows
problems, among them the runner reading and writing its files in the
locale's encoding. What the criterion protects still holds: the runner
computes no refusals, and `timing.json` holds what it held. Judge it by
`git diff origin/fix/TCW-223 -- evals/run_evals.py`, which shows only
`encoding="utf-8"` added to the runner's reads, writes and subprocess calls.
