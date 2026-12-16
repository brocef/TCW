# Plan — Deliver stage instructions through a Claude-only skill that injects `tcw work stage prompt`, and require agents and subagents to run it

Ten tasks, then the documentation block and two paid live checks. Ordered so
bare `pytest` is green at every commit boundary: each task that moves text
also moves whatever pins that text, in the same commit.

Ordering principle:

- **CLI output first** (tasks 2–3). D3 and D5 are the parts every harness
  reads, depend on nothing else, and are what the skills' fallbacks lean on.
- **The guard is isolated** (tasks 4–5). It is the riskiest change, because it
  runs on every Bash call of every plugin user. Its script and its whole
  refuse/allow table land first with nothing wired to it; the `hooks.json`
  entry that turns it on is a separate commit that can be reverted alone.
- **The grader before the skills** (task 6 before task 7).
  `tests/test_eval_coverage.py` fails on a shipped skill no case names, and a
  case may only name a predicate the vocabulary declares. So the predicate
  exists first, and the skills land in the same commit as the A8 case that
  covers them.
- **Wording after the skills exist** (task 8), so no shipped text names a skill
  that is not there.
- **Money last** (tasks 10–11): the live injection runs and the A8 eval run
  measure the finished tree.

Who does what, as the requester chose: this plan and every move in the main
session; tasks 1–9 and 12 by one implementing subagent in a git worktree; the
review by the reviewer agent; tasks 10–11 and qa in the main session, because
they spend money and need the user's Claude Code settings (agent teams on).

A worktree runs the primary checkout's code unless it has its own environment
(`AGENTS.md`, "Working in a git worktree"): the subagent runs
`python -m venv .venv && .venv/bin/pip install -e '.[dev]'` in the worktree
root first, and uses `.venv/bin/pytest` and `.venv/bin/tcw` from there.

Line numbers below are the spec's (`main` at `94e2d3c5`). Task 1 exists
because they will have moved.

---

## Task 1 — Wait for TCW-199, then re-locate every cited place

**Files:** none changed.

TCW-199 (`impl-199`) changes `tcw/work/cli.py` (moving `_print_resolution` and
`_resolved` into `tcw/prompt_output.py`), the `prompt_fallback` snapshot,
`tcw/work/prompts/implement.md`, `skills/README.md`, `skills/work/SKILL.md`,
`SHIPPED` in `tests/test_shipped_text.py` and `evals/evals.json`. This item is
recorded as blocked by it.

1. Confirm TCW-199 is merged to `main` (`tcw work show TCW-199` at `completed`,
   and its last commit an ancestor of `origin/main`). Until then, implement
   does not start.
2. Branch the worktree from that `main`.
3. Find each place the spec cites by **its text, not its line number**: the
   composition block in `_stage_prompt`; `_prompt_target`; `_move` and
   `_report`; `stage_header` and `stage_footer`; the stage-text references in
   the skills and procedures listed under the spec's Problem; the grader
   lines under D7; the `SHIPPED` set and `_placeholder`. Where TCW-199 moved
   or reworded one, the task below that edits it follows the new location.
4. If TCW-199 changed what one of these places *does* (not only where it is),
   stop and report it: the spec may need a revision before implement goes on.

**Proves it:** `git merge-base --is-ancestor <TCW-199's last commit> HEAD`
exits 0, and the implement round lists any place that moved.

**Done on 2026-12-15, against `main` at `8fc68f4` (TCW-199 merged).** What
moved, and nothing changed what it does:

- `tcw/work/cli.py`: `_print_resolution` and `_resolved` now come from
  `tcw/prompt_output.py`. `_move` is at `:509`, `_report` `:518`,
  `_prompt_target` `:597`, `_stage_prompt` `:626`, and the header composition
  `:645`.
- `tcw/work/resolve.py`: `stage_header` is at `:466`, `stage_footer` `:473`.
- `tests/test_prompt_fallback.py`'s docstring now records TCW-199's
  re-capture. Task 2 adds this item's after it.
- `tests/test_shipped_text.py`: `SHIPPED` gained `capabilities-create` and
  `taxonomy-create`; `_placeholder` is at `:288`, unchanged.
- `evals/evals.json` gained no A case. A8 is free.
- `skills/work/SKILL.md` gained one sentence, at `:32`. The lines D6 cites
  after it are one lower.

## Task 2 — The header's length sentence, and an empty item read as none (D3)

**Files:** `tcw/work/resolve.py`, `tcw/work/cli.py`,
`tests/work/test_stage_bookends.py`,
`tests/work/jira/test_jira_stage_bookends.py`, `tests/work/test_compose.py`,
`tests/fixtures/prompt_fallback/unconfigured.json`,
`tests/test_prompt_fallback.py`.

1. `stage_header(target, lines)` (`resolve.py:434`): append D3's two sentences,
   word for word, after the existing two, keeping the header one line.
   "This text ran no checks." stays first and unchanged (`evals/grade.py:60`).
2. In `_stage_prompt` (`cli.py:677`), compute N after the parts are joined.
   The header is one line and its own digits do not change the line count, so
   build the body first, then
   `n = len(body.splitlines()) + 1` and prepend `stage_header("<slug>", n)`.
   Assert in the test that the result equals
   `len(stdout.splitlines())`, not the formula.
3. In `_stage_prompt`, before `_prompt_target` (`cli.py:664`, `:668`), treat an
   item argument that is the empty string as absent, so `''` never reaches
   `resolve_item`.
4. Nothing changes for a stage that resolves to nothing (`cli.py:647-655`) or
   for `--no-exec`.
5. Update the two direct `stage_header` callers in tests
   (`test_stage_bookends.py:102`, `test_compose.py:220`).
6. New tests:
   - criterion 4, every stage with instructions, both backends: line 1 holds
     `This text ran no checks.`, `It is N lines long` with N equal to the
     printed line count, and the subagent sentence;
   - criterion 5: a silenced stage prints nothing on stdout through the CLI;
   - criterion 6: `tcw work stage prompt inbox ''` exits 0 and prints exactly
     what `tcw work stage prompt inbox` prints; the same for `spec ''` against
     `spec`.
7. Re-capture the snapshot on purpose, as its docstring requires:
   `python tests/fixtures/prompt_fallback/capture.py <tmp>`, then check that
   **only line 1 of each stage's stdout** changed between the old and the new
   `unconfigured.json` (a short Python comparison, run and shown in the
   implement round). Add a paragraph to `tests/test_prompt_fallback.py`'s
   docstring naming this re-capture and its reason, as the earlier
   re-captures did (TCW-199's is the latest).

**Proves it:** the new tests fail before steps 1–3 and pass after;
`pytest tests/work tests/test_prompt_fallback.py tests/test_eval_grading.py`
passes (the grader still recognises the header).

## Task 3 — `tcw work advance` names the next stage's instructions (D5)

**Files:** `tcw/work/cli.py`, `tests/work/test_advance.py`,
`tests/work/jira/test_jira_advance.py`.

1. In `_move` (`cli.py:508`), after `_report`, when the call was not a dry run,
   the outcome is `OK` or `MOVED_WITH_PROBLEM`, and the stage moved to has
   `prompt=True` in `model.py`, write D5's line to standard error, word for
   word, naming the item's full identifier. For `inbox`, the command named
   has no item.
2. Standard output is unchanged.
3. Before writing, grep the suite for tests that assert `advance`'s stderr is
   empty or equals a fixed string; update each in this commit.
4. New tests, both backends (criterion 8): the line after a plain advance;
   after an outcome of `MOVED_WITH_PROBLEM` (a failing post hook); after
   `--to inbox` (filesystem backend), naming `tcw work stage prompt inbox`
   with no item; stdout still the stage name alone; and no line for
   `--dry-run`, a refused move, an `ERROR`, or a move to `completed`.

**Proves it:** the new tests fail before step 1 and pass after;
`pytest tests/work` passes.

## Task 4 — The guard script and its table, not yet wired (D4)

**Files:** `scripts/stage_prompt_guard.py` (new, executable),
`tests/test_stage_prompt_guard.py` (new).

1. Write the test first: every command in criterion 7's refuse list yields
   JSON with `hookSpecificOutput.permissionDecision == "deny"` and a reason
   naming the `stage-prompt` skill and reading the saved output in parts;
   every command in the allow list, non-Bash input, invalid JSON and an
   unbalanced quote yield no output and exit 0. Feed the script hook JSON of
   the shape Claude Code sends (`tool_name`, `tool_input.command`) through a
   subprocess, as Claude Code would.
2. Write the script as D4 describes: strip here-document bodies; split with
   `shlex.shlex(punctuation_chars=True, posix=True)`; walk simple commands
   separated by `;`, `&&`, `||`, `&`, newlines, and pipelines by `|`/`|&`;
   identify `tcw` (bare, `*/tcw`, `python`/`python3 -m tcw`, skipping
   `-C <folder>`) followed by `work stage prompt`; refuse when a later command
   in the same pipeline is one of the eleven named filters. A fast path: when
   the raw command does not contain `stage prompt`, exit 0 before importing
   anything beyond `sys` and `json`.
3. Every exception, and any input that is not a Bash call, ends in exit 0 with
   no output.
4. Shebang `#!/usr/bin/env python3`, standard library only, mode 0755.

**Proves it:** `pytest tests/test_stage_prompt_guard.py` passes, and each
refuse case was seen failing before the refusal logic was written (shown in
the implement round). Nothing is wired yet, so no session's behaviour changes.

## Task 5 — Wire the guard into the plugin

**Files:** `hooks/hooks.json`, `tests/test_plugin_manifests.py`.

1. Add a `PreToolUse` entry with matcher `Bash` running
   `"${CLAUDE_PLUGIN_ROOT}"/scripts/stage_prompt_guard.py`, beside the
   existing `SessionStart` entry.
2. New test: the entry exists with that matcher and command, and the script
   it names exists and is executable.
3. Check that the scripts folder ships wherever `session_bootstrap.sh` does
   (plugin manifests, any packaging exclusion list); nothing should need to
   change, and if it does, change it here.

**Proves it:** `pytest tests/test_plugin_manifests.py` passes. A separate
commit, so the guard can be turned off by reverting it alone.

## Task 6 — The grader reads a skill load as reading the stage (D7, grader half)

**Files:** `evals/grade.py`, `evals/evals.json` (predicate vocabulary only),
`tests/test_eval_grading.py`.

1. `p_ran_stage_prompt` (`grade.py:298`) also passes on a successful Skill
   call naming `stage-prompt` or `stage-subagent`, bare or `tcw:`-prefixed,
   whose arguments' first word is the stage: a `stage-prompt` result
   beginning `Launching skill:`, a `stage-subagent` result containing
   `completed (forked execution)`, neither an error. With `empty: true`, a
   successful load passes.
2. A `by` argument: `by: subagent` keeps only events whose
   `parent_tool_use_id` is not null, except that a `stage-subagent` call from
   any agent passes. Declare `by` in the predicate's `args` in `evals.json`
   (`tests/test_eval_grading.py:812-818`).
3. New predicate `used_stage_skill(stage, skills)`, declared in `evals.json`.
4. Update the stale text: the docstring at `grade.py:17-25`, the
   `ran_stage_prompt` description at `evals.json:60`, the docstring at
   `tests/test_eval_grading.py:822-826`.
5. Tests for every bullet of criterion 11, with stream fixtures built from the
   shapes recorded in the spec's "What the eval stream shows" (Skill
   `tool_use`, then a `tool_result` of `Launching skill: …` or
   `Skill "…" completed (forked execution).`, each with its
   `parent_tool_use_id`).
6. **Mutation-check** each new assertion: break the condition it claims to
   observe (accept any skill name; ignore the stage word; ignore the error
   flag; ignore `parent_tool_use_id`), confirm the test goes red, read why,
   restore. Record each in the implement round.

**Proves it:** `pytest tests/test_eval_grading.py tests/test_eval_coverage.py`
passes, and the implement round lists every mutation and the test that caught
it.

## Task 7 — The two skills, their A8 case, and their guards (D1, D2, D7 case, D8)

**Files:** `skills/stage-prompt/SKILL.md` (new),
`skills/stage-subagent/SKILL.md` (new), `tests/test_stage_skills.py` (new),
`tests/test_shipped_text.py`, `skills/README.md`,
`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` (if it holds
the long description), `.codex-plugin/plugin.json`, `evals/evals.json`,
`evals/coverage.py`.

1. Write `tests/test_stage_skills.py` first, from criteria 1 and 2: front
   matter keys; exactly one line starting `` !` ``, equal to
   `` !`tcw work stage prompt '$stage' '$item' 2>&1 || true` ``; no line of any
   file in `tcw/work/prompts/` appears in either skill (ignoring blank lines
   and lines shorter than 30 characters, so a stray `---` does not match);
   `stage-prompt`'s fallback names `head`, `tail`, `sed`, `grep`, and it has a
   saved-file section; `stage-subagent` says before its injection line that
   `inbox`, `request` and a qa a person decides are not handed over, contains
   `$ARGUMENTS`, and says in one sentence not to run `tcw work advance` or
   `tcw work discard`.
2. Write both skills, body in the order D1 and D2 give. Start from
   `git show 781894e6^:skills/work-stage/SKILL.md` for the injection shape,
   and from an existing procedure skill for the version-check paragraph and
   the Document command summary block. Neither skill holds stage text.
3. `tests/test_shipped_text.py`: add both files to `SHIPPED`; teach
   `_placeholder` `'$name'` and `$name`; leave `work-stage` a deleted name.
4. `skills/README.md`: rows for both skills, verdict **composes already**,
   citing `commands-pause-work` as precedent; set `dynamic_skill: true` in
   both front matters so `tests/test_dynamic_skill_marker.py` agrees.
5. Plugin manifests: both long descriptions list both skills
   (`tests/test_plugin_manifests.py`). Pi needs nothing.
6. `evals/evals.json`: case A8 exactly as D7 gives it (fixture and arms of A3,
   the prompt, `invokes` naming both skills, the three assertions, no move
   asserted). Update the A-case notes at `:249`, `:295`, `:341`.
7. `evals/coverage.py`: both skills covered by A8, with a `PARTIAL` entry
   saying one run takes one route; update the exclusion reasons at `:40-45`
   that say no skill injects the text.
8. `python -m evals.run_evals --axis a --dry-run` lists A8 with its arms and
   spawns nothing.

**Proves it:** `pytest tests/test_stage_skills.py tests/test_shipped_text.py
tests/test_plugin_manifests.py tests/test_dynamic_skill_marker.py
tests/test_eval_coverage.py tests/test_eval_grading.py` passes; the dry run
shows A8.

## Task 8 — Every instruction that sends an agent to a stage names the skills (D6)

**Files:** `skills/work/SKILL.md`,
`skills/commands-drive-work-to-completion/SKILL.md`,
`skills/commands-plan-work/SKILL.md`, `skills/commands-process-inbox/SKILL.md`,
`skills/extras-triage-issues/SKILL.md`, `tcw/work/procedures/create-work.md`,
`tcw/work/procedures/triage-issues.md`, `agents/reviewer.md`,
`skills/README.md`, a new test in `tests/test_shipped_text.py`.

1. Write the criterion 9 test first: in each file listed, every paragraph
   containing `tcw work stage prompt` also contains `stage-prompt` or
   `stage-subagent`, Document command summary blocks excepted; in the two
   procedures, the skill's name follows "where the TCW plugin is installed";
   `skills/work/SKILL.md`'s rule on subagents names `stage-subagent`, says
   what a brief holds with and without the Skill tool, and says a brief never
   carries a file path, a summary or an excerpt. And criterion 10: the
   reviewer runs `tcw work stage prompt review` and says to read all of its
   output without shortening or filtering it.
2. Make the edits D6 lists, place by place. The rule on briefs goes in the
   `work` skill only; the drive skill points to it.
3. `skills/README.md`: the three `commands-*` rows say they run stages
   through `stage-prompt`; the `reviewer` row still names the command.

**Proves it:** the new test fails before step 2 and passes after;
`pytest tests/test_shipped_text.py tests/test_shipped_prompts.py` passes (the
latter keeps CLI-printed text naming a skill only on the plugin-installed
condition).

## Task 9 — Records

**Files:** `docs/capabilities/skills/stage-prompt/`,
`docs/capabilities/skills/stage-subagent/`,
`docs/capabilities/plugin/refuse-a-shortened-stage-prompt/`,
`docs/taxonomy/stage-prompt-skill/`, `docs/taxonomy/stage-subagent-skill/`
(each `description.md` + state file, shaped like
`docs/capabilities/skills/commands-pause-work/` and
`docs/taxonomy/commands-pause-work-skill/`), and the `description.md` of each
changed capability in `capabilities.yaml`.

1. New capabilities `Supported`, each with its Feature term and
   `Subject: tcw.taxonomy/skill` (the hook: the plugin's subject term, as the
   other `plugin/` records have). New terms `kind: Feature`.
2. Changed capabilities: `work/run-a-lifecycle-stage` gains D3's header and
   the empty item; `work/advance-a-work-item` gains D5's line; the four skill
   capabilities say they load stages through `stage-prompt`, and the `work`
   one the rule on briefs.

**Proves it:** criterion 15's five `show` commands print records, and
`tcw validate` passes.

## Task 10 — Live injection runs (criterion 3) — costs money, main session

**Files:** none changed; results recorded in the implement round.

With the finished tree as the plugin, from a scratch project with one item:
`claude -p --plugin-dir <worktree> --permission-mode acceptEdits
--output-format stream-json --verbose`, the harness's flags.

- (a) main session invokes `tcw:stage-prompt implement <item>`;
- (b) a subagent invokes it;
- (c) agent teams on (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`), a named
  teammate invokes `tcw:stage-subagent implement <item> <note>`;
- (d) main session invokes `tcw:stage-prompt inbox`.

For (a)–(c), the received text contains the D3 header sentence,
`# Stage: implement` and the stage's closing `tcw work advance` line; (c) also
the note; (d) the inbox text. For (b) and (c), read it from the subagent's
transcript file under `~/.claude/projects/`. Also run once, by hand, a Bash
call of `tcw work stage prompt implement <item> | head -5` in a session with
the plugin loaded, and record that the guard refused it.

**Proves it:** the four results and the guard refusal, quoted in the
implement round. If one fails, the item goes back to the task that owns it;
if Claude Code's behaviour changed since 2.1.348, back to spec.

## Task 11 — The A8 eval run — costs money, main session

`python -m evals.run_evals --axis a --case A8`, then `python -m evals.grade eval-runs/<iteration>`. Record the per-arm
results, and that `isolation_problems` is empty, in the implement round. A
failing assertion is a finding to answer, not a reason to change the
assertion.

## Task 12 — Documentation block

Invoke the `documentation-sync` skill. Expected to fire, and what each gets:

- **`README.md`** [Public-API]: the list of skills gains both.
- **`docs/guide/<topic>.md`** [Guide-Topic-Change]: `docs/guide/work.md`
  where it describes reading a stage (`:612`) names the skill, the header's
  length sentence and the advance line.
- **`skills/<component>/SKILL.md`** [Skill-Driven-Component]: done in task 8;
  the sync confirms it.
- **`docs/development/use-cases.md`** [Project-Setup-Change]: S-2 gains a line
  naming the two skills, the hook and the advance line; S-6 notes the brief
  rule.
- **`docs/release-notes/upcoming/<folder>.md`** [Public-API] and
  **`docs/changelogs/upcoming/<folder>.md`** [Any-Code-Change]: one entry
  file each, named by this item's folder name.
- **`AGENTS.md`** (not an entry, but cited by D8 and criterion 13): `:20` and
  `:157-162` no longer say no skill injects the stage text; the "Measuring the
  skill layer" paragraph about `tcw work stage prompt` being "the one source
  of stage text and no skill injects it" is reworded so the first half stays
  true and the second goes.

Expected **not** to fire, each to be confirmed by the skill:
`CONTRIBUTING.md` (no change to how TCW is worked on, beyond AGENTS.md),
`docs/development/documentation.md` (no Markdown file outside the folder
map: `skills/<name>/SKILL.md` is already a row), `docs/guide/jira.md` (no
ticket behaviour changes), `examples/<setup>/README.md` (no example's command
changes), `skills/configure/references/` (no key changes).

**Proves it:** the skill's report, and `pytest tests/test_documentation_layout.py`.

---

## Verification

What the tests cannot check, and how it is checked instead:

- **That injected text reaches an agent** — task 10's live runs, read from
  transcripts, because the stream does not carry it.
- **That agents use the skills unprompted** — task 11's A8 run and the
  existing A cases. One run measures one route (the `PARTIAL` entry).
- **That the guard does not slow ordinary Bash calls noticeably** — time
  1,000 runs of the script on a command without `stage prompt` and record the
  mean in the implement round; the fast path should keep it near Python's
  start-up time.
- **Criterion 13's wording** — checked by hand against the four files it names.
- **Codex and Pi** — not run. Covered by the fallback text (task 7's tests)
  and the CLI output (tasks 2–3), as the spec's checklist item 10 says.
- **Full suite** (criterion 16) — `pytest` from the worktree root, as CI runs
  it, before the item leaves implement.

## Coverage of the criteria

| Criterion | Task |
| --------- | ---- |
| 1, 2 | 7 |
| 3 | 10 |
| 4, 5, 6 | 2 |
| 7 | 4, 5 |
| 8 | 3 |
| 9, 10 | 8 |
| 11 | 6 |
| 12 | 7 (A8, coverage), 11 (the run) |
| 13 | 6, 7, 12 |
| 14 | 2 (snapshot), 5, 7 |
| 15 | 9 |
| 16 | every task; final run before review |

## Where implement found this plan wrong

Recorded on 2026-12-16; the implement round gives the detail.

- **Task 5.** Running `scripts/stage_prompt_guard.py` directly, by its
  `#!/usr/bin/env python3` line, turns the guard off silently on Windows,
  where `python3` is often a Microsoft Store stand-in that exits 49 and
  Claude Code shows nothing. The hook runs `scripts/stage_prompt_guard.sh`
  instead, which finds a Python that runs. The executable-bit tests read
  the mode git records, because Windows has none.
- **Task 7, step 5.** Neither `.claude-plugin/plugin.json` nor
  `marketplace.json` has a long description listing skills; only
  `.codex-plugin/plugin.json` does, and only it changed.
- **Task 12.** `README.md` has no list of skills; it points to
  `docs/guide/ai-harness.md`, which gained the two skills instead.
- **Task 11.** The eval harness needed two fixes before A8 could be graded at
  all: the grader crashed on a refused tool call's text-only `message`, and
  the isolation check counted Claude Code's built-in plugins as leaked.
