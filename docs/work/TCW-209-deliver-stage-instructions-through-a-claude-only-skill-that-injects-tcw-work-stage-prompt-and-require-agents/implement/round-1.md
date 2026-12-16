# Implement round 1

This item changes TCW's own code, so it was worked in a git worktree on branch
`fix/TCW-209`, with the worktree's own virtual environment, and the lifecycle
was not driven through the `tcw` CLI built from it. Two sessions did the work.
A cloud session wrote the plan, did task 1, and had one implementing subagent
do tasks 2–6 and start task 7. The user then moved the work to a local
session, which stopped the cloud session, took over its branch
(`claude/quirky-galileo-0rel2a`, last commit `149fe1a4`), and finished the
rest: tasks 7–9 and 12 by one implementing subagent, then the Windows fix,
the paid tasks 10–11, and the two eval harness fixes. The final commit is
`a0e35488`, with `main` merged in at `c81f5f31`.

## What was done, task by task

1. **Task 1** (`c335beb2`): TCW-199 was confirmed merged (`8fc68f4d`), and
   every place the spec cites was found again by its text. What moved is
   listed in the plan under Task 1. Nothing changed what it does, so the spec
   needed no revision.
2. **Task 2** (`b1cb39e5`): `stage_header` takes the printed line count. The
   header line gains D3's two sentences, the text's length and the rule that
   a subagent loads the stage itself. An empty item argument reads as none.
   The `prompt_fallback` snapshot was re-captured, with only line 1 of each
   stage's output changed, and the re-capture is recorded in
   `tests/test_prompt_fallback.py`'s docstring.
3. **Task 3** (`1de508a4`): `tcw work advance` writes D5's `next:` line to
   standard error after a move onto a stage with instructions, on both
   backends. It writes nothing for a dry run, a refusal, an error or
   `completed`, and standard output is unchanged.
4. **Task 4** (`c7065973`): `scripts/stage_prompt_guard.py` and its full
   refuse/allow table in `tests/test_stage_prompt_guard.py`, not yet wired.
5. **Task 5** (`96bad68a`, then changed in `eb696818`, below): the guard is
   wired as a `PreToolUse` hook on `Bash` in `hooks/hooks.json`.
6. **Task 6** (`a5435e15`): the grader counts a `stage-prompt` or
   `stage-subagent` load as reading the stage, and gains `by: subagent` and
   `used_stage_skill`, each mutation-checked.
7. **Task 7** (`703b1c82`, replacing the cloud session's unreviewed
   work-in-progress commit `149fe1a4`): the two skills, checked against D1,
   D2 and criteria 1–2 rather than taken as written, plus
   `tests/test_stage_skills.py`. Also in this commit:
   - case A8;
   - the coverage `PARTIAL` entry;
   - the stale A-case notes reworded;
   - `SHIPPED` updated;
   - the skill count in `tests/test_check_versions.py` (16 to 18) and in
     `tests/test_docs_describe_3_0.py`.

   Six mutations of the skill tests were each seen red for the right reason:
   - unquoted arguments in the injection line;
   - `inbox` dropped from the never-handed-over list;
   - `discard` dropped;
   - `head` dropped from the fallback;
   - `context: fork` changed;
   - a real line of `implement.md` pasted into a skill.

   `tests/test_one_owner_per_fact.py` caught three near-copies of the same
   paragraph, which were reworded.
8. **Task 8** (`3fa77d7d`): every instruction D6 names now names
   `stage-prompt`. In the two procedures it comes only after "where the TCW
   plugin is installed". The `work` skill gains the rule on briefs, which the
   drive skill points to. The reviewer reads its whole output. The new
   criterion 9 and 10 tests showed 12 failures before the edits and none
   after. Mutation: putting the skill name before the plugin condition goes
   red.
9. **Task 9** (`af535feb`): three new capabilities and two new Features,
   written with the add commands after reading both create procedures, and
   six changed capability descriptions. `tcw validate` passes.
10. **Task 12** (`99636fa0`): the `documentation-sync` skill was run against
    `tcw work docs`. What changed:
    - `docs/guide/work.md` and `docs/guide/ai-harness.md`;
    - `AGENTS.md` (line 20 and "Measuring the skill layer");
    - S-2 and S-6 in `docs/development/use-cases.md`;
    - the upcoming release-note and changelog entries.

    Confirmed not to fire: CONTRIBUTING, `documentation.md`, `jira.md`, the
    examples, and the configure references.
11. **The Windows fix** (`eb696818`): see the first item under "What the
    plan or spec got wrong".
12. **Task 10, the live runs** (Claude Code 2.1.348, `claude -p --plugin-dir
    <worktree> --permission-mode acceptEdits --output-format stream-json
    --verbose`, scratch project from `evals/seed_fixture.py --customized`,
    item `demo-app.work/2026-12-16-login-is-slow`), about $2.47 in all:
    - (a) The main session invoked `tcw:stage-prompt implement <item>`. The
      injected text in the stream holds `This text ran no checks.`,
      `It is 79 lines long`, the subagent sentence, `# Stage: implement` and
      `When this stage's output is written, run tcw work advance …`, and no
      literal `` !`tcw``.
    - (b) A general-purpose subagent invoked it. It quoted back
      `It is 79 lines long: read all of it before starting, …`,
      `# Stage: implement` and the closing `tcw work advance` line.
    - (c) With `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`, a named teammate
      invoked `tcw:stage-subagent implement <item> NOTE-7731: …`. The forked
      agent's transcript (`subagents/agent-a9b2dfb5440c907a0.jsonl`) holds
      the header sentence, the length sentence, `# Stage: implement`, the
      closing advance line and `NOTE-7731`. The teammate itself sees only
      the forked agent's report, which is how `context: fork` works.
    - (d) The main session invoked `tcw:stage-prompt inbox`, and the text
      holds the header and `# Stage: inbox`.
    - The guard, in a real session: `tcw work stage prompt implement <item> |
      head -5` came back as a tool error with the guard's message:
      "A stage's instructions must be read whole: this command sends
      `tcw work stage prompt` into a command that shortens or filters it. …"
13. **Task 11, the A8 run** (`python -m evals.run_evals --axis a --case A8`,
    $1.53). The run first exposed two harness bugs, fixed in `232bc2b9` (see
    "What the plan or spec got wrong"). Graded with the fixes:
    - **Control arm, 2 of 2.** The main session's first tool call loaded
      `tcw:stage-subagent` for implement.
    - **Customized arm, 2 of 3.** `ran_stage_prompt` (by a subagent) and
      `used_stage_skill` pass. `nonce_in_artifact` fails: no implement round
      was written.

    The cause is the harness, not this item. Its settings hold no permission
    rules, so in headless `acceptEdits` mode every `python3` call the
    subagent made was refused (`system`/`permission_denied` events). The
    implement stage requires watching a new test fail first, so the subagent
    stopped before writing code or a round, which is what the stage tells it
    to do. The assertion was left unchanged, as the plan requires. Re-checked
    with the fixed check, `isolation_problems` is empty in both arms.

## Test result

The full suite at `a0e35488` (with `main` merged in at `c81f5f31`):
`.venv/bin/pytest -q -p no:cacheprovider -rf` gives
`9919 passed, 118 skipped in 1134.27s`, exit 0. `tcw validate` gives
`0 errors, 0 warnings, 0 unresolved`.

The guard's cost on an ordinary Bash call:
- macOS, under heavy load: 12.2 ms through the wrapper, against 262 ms for
  the Python script run directly.
- Windows (Git Bash): about 47 ms through the wrapper.
- A command that contains "stage prompt" starts Python twice, once to test
  it and once to run the guard: about 0.5 s on macOS and 0.7 s on Windows
  under pyenv-win.

## What the plan or spec got wrong

- **The guard was silently off on Windows (plan task 5).** Starting the
  script through `#!/usr/bin/env python3` fails on Windows, where `python3`
  is often the Microsoft Store stand-in that exits 49. Claude Code treats
  that as a non-blocking hook error and shows nothing, so the guard did
  nothing. A Claude Code session on the user's Windows 11 machine found
  this.
  - The hook now runs `scripts/stage_prompt_guard.sh`. It allows any input
    without "stage prompt" without starting Python. Otherwise it uses the
    first of these that runs `-c ''`: the Python on the installed `tcw`'s
    first line, `python3`, `python`, `py`. It always exits 0.
  - The executable-bit tests read the mode git records.
  - Re-tested on that machine at `c81f5f31`, it works in three setups: a
    real `python3`, the Store stub beside a real `python` (refused
    correctly), and no working Python at all (Bash unharmed, guard off).
    The two Windows test files gave 75 passed, 2 skipped; the skips are
    tests that build a PATH out of symlinks.
  - Two limits remain. On Windows `tcw` is usually an `.exe` launcher, so
    the "Python behind `tcw`" candidate never applies there. And a matching
    command costs about 0.7 s under pyenv-win. Neither blocks anything.
- **The plugin manifests (plan task 7, step 5).** The plan said to change
  both `.claude-plugin` long descriptions, but neither has one; only
  `.codex-plugin/plugin.json` lists skills.
- **README.md (plan task 12).** The plan said README.md lists the skills, but
  it has no such list. It points to `docs/guide/ai-harness.md`, which gained
  both skills.
- **The eval harness (plan task 11).** The plan assumed A8 could be graded
  as is. Two existing harness bugs had to be fixed first, both in
  `232bc2b9`:
  - The grader crashed on a refused tool call, because Claude Code 2.1.348
    writes it as a `system` event whose `message` is text. Every stream
    reader now goes through one `_content` helper. Five reader cases were
    red before the fix, and again when the old reading was put back.
  - The isolation check counted Claude Code's own plugins (path `builtin`,
    loaded in every session) as leaked. They are now left out, and a
    foreign plugin beside them is still reported (mutation-checked).
- **A8 cannot reach its nonce assertion yet.** The harness gives agents no
  permission to run Python, so no implement case can finish its tests in
  headless mode. That is a change to the harness, not to this item, and is
  left for a follow-up item.

All of these are recorded in the plan's new section, "Where implement found
this plan wrong".

## Records changed

- New capabilities:
  - `skills/stage-prompt`
  - `skills/stage-subagent`
  - `plugin/refuse-a-shortened-stage-prompt` (its description says the hook
    finds a Python that runs, so a Windows stand-in does not switch it off)
- New taxonomy Features:
  - `stage-prompt-skill`
  - `stage-subagent-skill`
- Changed capabilities:
  - `work/run-a-lifecycle-stage`
  - `work/advance-a-work-item`
  - `skills/work`
  - `skills/commands-drive-work-to-completion`
  - `skills/commands-plan-work`
  - `skills/commands-process-inbox`

## Rejections answered

None. This is the first round.
