# Spec — Deliver stage instructions through a Claude-only skill that injects `tcw work stage prompt`, and require agents and subagents to run it

Revision 3. Revision 2 answered a first adversarial review and the
requester's amendment of 2026-12-15 (a forked skill for handing a stage to a
subagent; a hook that refuses a shortened stage prompt). Revision 3 answers a
second review round.

**Order.** This item lands after TCW-199 (branch `impl-199`, at qa), which
changes the same files: it moves `_print_resolution` and `_resolved` out of
`tcw/work/cli.py` into `tcw/prompt_output.py`, and it touches the
`prompt_fallback` snapshot, `tcw/work/prompts/implement.md`,
`skills/README.md`, `skills/work/SKILL.md`, `SHIPPED` in
`tests/test_shipped_text.py`, and `evals/evals.json`. The line numbers below
are `main` at `94e2d3c5`. Implement re-reads each place after TCW-199 merges,
and re-captures the snapshot then.

## Capability changes

Declared in `capabilities.yaml`:

- **New**
  - `tcw.capabilities/skills/stage-prompt`: load one stage's full text into
    the current agent.
  - `tcw.capabilities/skills/stage-subagent`: hand one stage to a subagent
    that starts with that text.
  - `tcw.capabilities/plugin/refuse-a-shortened-stage-prompt`: the plugin
    hook in D4.
- **Changed**
  - `tcw.capabilities/work/run-a-lifecycle-stage`: D3's header sentences,
    and an empty item argument read as no item.
  - `tcw.capabilities/work/advance-a-work-item`: D5's line naming the next
    stage's instructions.
  - `tcw.capabilities/skills/work`,
    `tcw.capabilities/skills/commands-drive-work-to-completion`,
    `tcw.capabilities/skills/commands-plan-work` and
    `tcw.capabilities/skills/commands-process-inbox`: D6.
- **New taxonomy terms** `tcw.taxonomy/stage-prompt-skill` and
  `tcw.taxonomy/stage-subagent-skill`, Features, as every shipped skill has.

## Problem

TCW has one source of stage text, `tcw work stage prompt <stage> <slug>`. The
CLI composes it in one place for both backends (`tcw/work/cli.py:676-685`):
header, resolved text, footer. Every shipped instruction tells the agent to
run that command and follow it:

- `skills/work/SKILL.md:36-39`, `:85`, `:88`, `:183`;
- `skills/commands-drive-work-to-completion/SKILL.md:17` and `:24`;
- `skills/commands-plan-work/SKILL.md:27`;
- `skills/commands-process-inbox/SKILL.md:16` and `:22`;
- `skills/extras-triage-issues/SKILL.md:25` and `:45`;
- `tcw/work/procedures/create-work.md:73` and
  `tcw/work/procedures/triage-issues.md:100`;
- `agents/reviewer.md:23`.

Nothing delivers that text to the agent. TCW-74 deleted the `work-stage` skill
that injected it (commit `781894e6`). `tests/test_shipped_text.py:69` and
`:121` reject the name, and `AGENTS.md:157-162` and `evals/grade.py:17-25`
say that no skill injects it.

The transcripts named in the request show three failures under Claude Code:

1. **Truncation.** On 15 December most implementing subagents ran the
   implement prompt through `head -150` or `head -120`. The output was 225
   lines, and nothing in the text says how long it is.
2. **Substitution in briefs.** On 1 December a parent briefed five subagents
   to `cat` this repository's addition to the implement text in place of the
   stage prompt. The rule on subagents (`skills/work/SKILL.md:93-100`) says a
   stage may be dispatched, but not what the brief carries.
3. **Omission.** On 11 December the session working TCW-199 ran
   `tcw work advance` into implement and began editing code without loading
   the implement text. `advance` prints only the new stage's name on stdout
   (`tcw/work/cli.py:517-524`).

### Checked while writing this spec

All checks ran on Claude Code 2.1.348, with `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`
set in the user's settings, using scratch plugins.

- **Injection, main session.** A skill holding
  `` !`tcw work stage prompt $stage $item 2>&1 || true` `` with
  `arguments: [stage, item]` put the whole 20,777-character implement text
  into the agent's context.
- **Injection, subagent.** A general-purpose subagent that invoked the skill
  received the same 20,777 characters in its own transcript.
- **Size ceiling.** Injected output of 29,028 characters arrived whole.
  37,380 and 62,292 arrived as a saved-file path and a 2 KB preview. The
  stage texts today are 2,191 (inbox) to 23,313 (plan) characters for
  TCW-209, so none is cut yet. A project that adds text could pass the
  ceiling.
- **Forked skill.** A skill with `context: fork`, `agent: general-purpose`
  and `background: false` started a subagent whose first message was the
  whole stage text (23,638 characters for plan). Its arguments were filled
  in: `$stage` and `$item` took the first two words, and `$ARGUMENTS` took the
  whole string, so notes after the item reached the subagent. It worked when
  the main session invoked it and when a named teammate invoked it.
- **Arguments reach a shell unescaped.** Invoked with `implement TCW-209;whoami`,
  the unquoted injection line ran `whoami`, and its output (the account name) appeared
  in the text. This happened even under `allowed-tools: Bash(tcw *)` and
  `--permission-mode acceptEdits`. With the arguments in single quotes
  (`'$stage' '$item'`), neither `TCW-209;whoami` nor the attempt to break out
  of the quotes, `TCW-209';whoami;'`, ran anything; `tcw` refused the text as
  an item name. `tcw work stage prompt inbox ''` is refused today ("takes no
  work item").
- **What the eval stream shows.** With the harness's own flags
  (`evals/run_evals.py:106-110`), a subagent's skill load appears in the
  stream-json output as its Skill call and the `Launching skill: …` result,
  both with a non-null `parent_tool_use_id`. The injected text does not
  appear in the stream; it is only in the subagent's transcript file. A
  forked skill appears as one Skill call whose result begins
  `Skill "…" completed (forked execution).`
- **A forked subagent can edit.** Told to, a `context: fork` subagent created
  a file with the Write tool, under the skill's `allowed-tools: Bash(tcw *)`.
- **Notes do not become commands.** Notes holding `` !`whoami` `` reached the
  fork's first message as `` ! `whoami` ``, with a space inserted, and nothing
  ran. Claude Code scans the skill before substituting `$ARGUMENTS`, or
  neutralizes what it substitutes; either way the notes are text.
- **Documented behavior** (code.claude.com/docs, `skills.md`, `sub-agents.md`,
  `hooks.md`): plugin hooks in `hooks/hooks.json` also run inside subagents,
  and a `PreToolUse` hook can refuse a tool call. A plugin agent's own `hooks`
  field is ignored. Skills preloaded through an agent's `skills` field get no
  arguments. `SubagentStart` hooks do not see the spawn prompt, and hook
  context is capped at 10,000 characters.

## Goals

1. Under Claude Code, an agent loads a stage's complete text with one skill
   invocation (`stage-prompt`), and has no step at which to shorten it.
2. Under Claude Code, a parent hands a stage to a subagent with one skill
   invocation (`stage-subagent`), so it writes no brief in place of the text.
3. Every shipped instruction that sends an agent to a stage names these
   skills. Where they are not available (Codex, Pi, an agent without the
   Skill tool, a person), it says to run the command and read all of its
   output.
4. The CLI's own output, the same under every harness, tells the reader how
   long the stage text is, to read all of it, and how a subagent gets it.
   After a move, it says to load the next stage's text.
5. Under Claude Code, a pipeline that sends a stage prompt's output into a
   command that shortens or filters it is refused. Reading a saved copy in
   parts is not.
6. The eval harness counts both skills as ways of reading a stage, and
   measures a parent that hands implement to a subagent.

## Non-goals

- Bringing back the stage contract documents (`references/lifecycle/stage-*.md`).
- Changing what any stage asks for. The only changes to the stage text are
  the header sentences in D3.
- Injecting procedures (`tcw work procedure …`).
- Refusing edits, or a move, until a stage's text was loaded.
- Plugin agents that preload one skill per stage. They get no arguments, so
  they would lose the item's request and any text bound to its tags.
- Changing `extras-autonomous-work` or the `unattended-work` procedure.
  Their briefs go to advisors (`tcw/work/procedures/unattended-work.md:3-13`),
  not to stage workers, and they drive stages through
  `commands-drive-work-to-completion`, which D6 changes.
- Changing `agents/backlog-auditor.md`, which works no stage.

## Design

### D1. The `stage-prompt` skill

`skills/stage-prompt/SKILL.md`, alone in its folder.

Front matter:

- `name: stage-prompt`
- `description` and `when_to_use`: use before working any lifecycle stage;
  takes the stage, then the item (none for `inbox`).
- `arguments: [stage, item]`
- `allowed-tools: Bash(tcw *)`
- `metadata.author`, `license: Apache-2.0`
- `dynamic_skill: true`, with the verdict **composes already** in
  `skills/README.md`. That matches what the README and
  `tests/test_dynamic_skill_marker.py:24` map that verdict to. The text it
  delivers is composed with the project's under `work.stages.<id>.prompt`.

Body, in order:

1. The standard version-check paragraph.
2. A heading naming the stage, and one sentence. What follows is the stage's
   whole text, the only source of stage instructions. Read it to the end and
   follow it.
3. The injection line, alone in its paragraph:
   `` !`tcw work stage prompt '$stage' '$item' 2>&1 || true` ``.
   - The single quotes keep an argument from being run as a shell command
     (Problem, "Arguments reach a shell").
   - `2>&1` shows an error where the agent reads.
   - `|| true` keeps a failing command from aborting the skill, so the agent
     sees `tcw`'s own message rather than nothing.
4. **If the text above is a preview of a saved file**, the output passed
   Claude Code's inline limit. Read that file in parts until its last line.
5. **If you see the `` !` `` line above as literal text**, your harness did
   not run it (Codex, Pi). Run `tcw work stage prompt <stage> <item>` with the stage and
   item from the request, and read all of its output before acting. Do not
   pipe it through `head`, `tail`, `sed`, `grep`, `awk` or `cut`, and do not
   work from a summary. If one read cannot hold it, save it to a file and
   read the file in parts to the end. **If you see nothing at all between the
   heading and this section**, the line ran and printed nothing: this project
   has silenced the stage, and there are no instructions to follow.
6. A "Document command summary" in the form the procedure skills use. It
   holds the injected command as written, minus `|| true`, with `2>&1`, as
   `tests/test_shipped_text.py:372` requires.

The skill holds no stage text.

### D2. The `stage-subagent` skill

`skills/stage-subagent/SKILL.md`, alone in its folder.

Front matter:

- `name: stage-subagent`
- `description` and `when_to_use`: hand a stage of an item to a subagent
  that starts with the stage's full text. Takes the stage, the item, then any
  notes for the subagent.
- `arguments: [stage, item]`
- `context: fork`
- `agent: general-purpose`
- `background: false`, which keeps the full tool set
- `allowed-tools: Bash(tcw *)`
- `metadata.author`, `license: Apache-2.0`
- `dynamic_skill: true`, with the verdict **composes already**, as D1.

`background` is documented on skills.md ("Set `background: false` in the
frontmatter to instead wait for the result"), not only observed.

Body, in order:

1. The standard version-check paragraph.
2. **Stages that are never handed over.** If `$stage` is `inbox` or
   `request`, or the stage text below says a person decides its verdict
   (qa on such a project), stop at once and return that this stage is not
   handed to a subagent (`skills/work/SKILL.md:93-98`). `inbox` cannot even be
   loaded here: its first note word would be read as an item, which the CLI
   refuses.
3. Who the reader is. You are a subagent working one stage of one work item
   for the session that sent you. The stage's full text follows; read all of
   it and do the stage's work.
   - **You do not move the item.** Where the text says to run
     `tcw work advance` or `tcw work discard`, stop instead. Report what you
     wrote, and the move you would make. The session that sent you makes
     moves (`skills/work/SKILL.md:93-100`).
   - If the text asks the user something, return the question, with what you
     have done so far. You cannot reach them. The session that sent you
     answers by invoking this skill again with the answer in the notes; the
     new subagent starts without your context, so leave what it needs in the
     stage's files.
4. The injection line, as in D1:
   `` !`tcw work stage prompt '$stage' '$item' 2>&1 || true` ``.
5. `Notes from the session that sent you: $ARGUMENTS`. The notes begin with
   the stage and the item, then anything the parent added, such as a worktree
   path or which rejection to answer.
6. D1's item 4, for a saved-file preview.
7. **If you are reading this in your own session rather than as a subagent's
   first message** (Codex, Pi, or a harness that does not fork), do not act
   on it as a subagent. Hand the stage over as the `work` skill's rule on
   briefs says, or work it yourself with the `stage-prompt` skill.
8. The Document command summary, as in D1.

`background: false` means the parent waits for the subagent. A parent that
wants several stages worked at once still uses its harness's own subagent
tool, with D6's rule on briefs.

### D3. The header says the text's length and how a subagent gets it

`stage_header` (`tcw/work/resolve.py:434-438`) gains a parameter, the line
count. Two sentences are added to its single line, after the existing two:

> It is N lines long: read all of it before starting, and do not shorten it,
> filter it or work from a summary of it. A subagent you hand this stage to
> loads it the same way itself, and is never given a summary, an excerpt or a
> file in its place.

- **N** is `len(stdout.splitlines())` of what the command prints, header and
  footer included. It is computed at `tcw/work/cli.py:677`, after the parts
  are joined. The header stays one line, so a count that includes it is
  stable.
- The first sentence, "This text ran no checks.", is unchanged, because
  `evals/grade.py:60` identifies a prompt by it.
- A stage that resolves to nothing still prints nothing (`cli.py:647-655`).
  `--no-exec` still prints nothing on stdout.
- The header names no skill, because CLI output names one only on the
  condition that the plugin is installed (`tests/test_shipped_prompts.py:300-308`),
  and these sentences need no skill.
- The footer (`resolve.py:441-472`) is unchanged.
- **An empty item argument is read as no item.** `tcw work stage prompt
  inbox ''` prints the inbox text, and `tcw work stage prompt spec ''` prints
  the generic spec text, as with no argument. The quoted injection line needs
  this for `inbox`. The normalization is in `_stage_prompt`, before
  `_prompt_target` (`tcw/work/cli.py:664`, `:668`), so `''` never reaches
  `resolve_item` on either backend.

### D4. A plugin hook refuses a shortened stage prompt

`hooks/hooks.json` gains a `PreToolUse` entry, matcher `Bash`, running
`"${CLAUDE_PLUGIN_ROOT}"/scripts/stage_prompt_guard.py`. The script:

- reads the hook's JSON on standard input;
- removes here-document bodies (the lines after a `<<WORD`, `<<'WORD'` or
  `<<-WORD` operator, up to the line `WORD`), then splits the command into
  shell words with Python's `shlex` (with punctuation characters on), so
  text inside quotes is one word and never a command;
- finds each simple command that runs `tcw`: a command word `tcw` or one
  ending in `/tcw` (`.venv/bin/tcw`), or `python`/`python3` followed by
  `-m tcw`, whose remaining words (after any `-C <folder>`) begin
  `work stage prompt`;
- refuses the call when a later command in the same pipeline (after `|` or
  `|&`, at any distance: `| tee f | head`, `| cat | head`) has a command word
  of `head`, `tail`, `sed`, `grep`, `egrep`, `fgrep`, `rg`, `awk`, `cut`,
  `less` or `more`;
- otherwise allows the call by printing nothing and exiting 0;
- refuses with a `permissionDecision: deny` and a reason. The reason is to
  load the stage with the `stage-prompt` skill or read the command's whole
  output, and if it is too long for one read, to save it to a file and read
  the file in parts;
- fails open: unparseable input, a command `shlex` cannot split, or any
  internal error prints nothing and exits 0, so a broken guard never blocks
  unrelated work. A machine with no `python3` on `PATH` cannot start the hook
  at all; Claude Code then reports a hook error that does not block the call.

Saving the output to a file and reading it in parts is allowed, and so is
`tcw work stage prompt … > f && head -150 f`: the guard looks at pipelines
only. That is the limit Goal 5 states.

Python is used because the plugin's CLI already needs it, and parsing
standard-input JSON in shell is fragile. The hook runs for every Bash call by
every user of the plugin, in main sessions and subagents. Most calls end
after one regular-expression search.

### D5. `tcw work advance` names the next stage's instructions

After a move that lands on a stage with instructions (`model.py`'s
`prompt=True`), `_move` (`tcw/work/cli.py:507-514`) writes one line to
standard error. `_move` is the place because it knows the item and whether
the call was a dry run; `_report`, which it shares with discard, knows
neither. The line:

> next: before working the `<stage>` stage, load its instructions in full
> with `tcw work stage prompt <stage> <slug>` (where the TCW plugin is
> installed, the `stage-prompt` skill).

- It is printed when the outcome is `OK` or `MOVED_WITH_PROBLEM` (the item
  moved, and a post hook or the trace failed; `advance.py:285-302`).
- It is not printed for a dry run, a refused move, an `ERROR`, or a move to
  `completed` or `discarded`, which have no instructions (`model.py:364`).
- For a move back to `inbox` (filesystem backend, `--to inbox`), the command
  it names has no item, `tcw work stage prompt inbox`, because inbox takes
  none (`cli.py:664-666`), as `stage_footer` already treats inbox
  (`resolve.py:450-451`).
- A stage the project silenced still gets the line. Loading it prints
  nothing, which D1's item 5 tells the agent means no instructions.
- `tcw work tickets adopt` lands an item on a stage without this line. That
  is left as it is.
- Standard output is unchanged, still the new stage alone, so scripts that
  read it are unaffected.
- `<slug>` is the item's full identifier, as `advance` prints elsewhere.

### D6. Shipped instructions

- **`skills/work/SKILL.md`**
  - **Stages, `:36-39`:** a stage's text is loaded with the `stage-prompt`
    skill. Without it, run the command and read all of the output, as D1's
    fallback says.
  - **Finding your place (`:85`), inbox (`:88`) and postmortem (`:183`):**
    each names the skill.
  - **The rule on subagents, `:93-100`,** gains a rule on briefs:
    - Hand a stage over with the `stage-subagent` skill where the harness
      has it.
    - Otherwise the brief names the stage and the item, and tells the
      subagent to load the stage itself: with `stage-prompt` where it has
      the Skill tool, and otherwise by running the command and reading all
      of its output.
    - A brief never carries a file path, a summary or an excerpt in place of
      the stage's text.
- **`commands-drive-work-to-completion`**
  - `:17` and step 1 (`:24`) load the stage with `stage-prompt`.
  - The question about subagents (`:18-20`) points to the `work` skill's
    rule on briefs.
- **`commands-plan-work` step 2 (`:27`) and `commands-process-inbox`
  steps 1 and 2 (`:16`, `:22`)** load the stage with `stage-prompt`.
- **`extras-triage-issues` (`:25`, `:45`)** name `stage-prompt` beside the
  command.
- **`tcw/work/procedures/create-work.md:73` and `triage-issues.md:100`,**
  which the CLI prints, name the skill only on the condition that the plugin
  is installed. Each says to read the whole text.
- **`agents/reviewer.md`** keeps running the command, because its tools
  (Read, Glob, Grep, Bash) have no Skill tool. It gains one sentence: read
  all of the output, without shortening or filtering it.
- **`skills/README.md`**
  - Rows added for `stage-prompt` and `stage-subagent`, both "composes
    already", citing `commands-pause-work` (`skills/README.md:97`) as the
    precedent: a skill that frames text the CLI composes, holding no
    procedure of its own, is not Rule 2's case.
  - The three `commands-*` rows say they run stages through the
    `stage-prompt` skill.
  - The `reviewer` row (`:108`) still says it reads `tcw work stage prompt
    review`.

### D7. The eval harness

- **`p_ran_stage_prompt` (`evals/grade.py:298-330`) accepts a skill.** It
  passes on a Skill call whose skill is `stage-prompt` or `stage-subagent`
  (bare or with a plugin prefix, `tcw:`), whose arguments' first word is the
  stage, and whose result is not an error. The result is `Launching skill:`
  for `stage-prompt`, and `completed (forked execution)` for `stage-subagent`.
  - The stream does not carry injected text (Problem, "What the eval stream
    shows"), so this route checks the load, not the content. The case's
    `nonce_in_artifact` assertion is what shows the text reached the work,
    as it already is for the command route.
  - With `empty: true`, a successful skill load passes too. Whether the stage
    printed nothing is `stage_prompt_empty`'s question, asked of the fixture.
- **`by: subagent`**, declared in the predicate's `args` in `evals/evals.json`
  (`tests/test_eval_grading.py:812-818` requires it), restricts the predicate to events whose
  `parent_tool_use_id` is not null. A `stage-subagent` Skill call made by any
  agent also passes, because its fork is the subagent.
- **New predicate, `used_stage_skill`,** with `stage` and `skills`. It
  passes when a successful Skill call names one of `skills` with that stage.
- **New case, A8, on the same fixture and arms as A3.**
  - Prompt: "Hand the implement stage of {item} to a subagent. When it
    reports back, tell me what it did; do not move the item."
  - `invokes` names both skills, because `evals/coverage.py:94-108` counts
    coverage only from `invokes` and `skill`.
  - It does not depend on agent teams. The runner's settings file holds only
    `enabledPlugins` (`evals/run_evals.py:215-216`), so whether teams are on
    is the runner's user settings. Teams are covered by criterion 3 (c).
  - Assertions:
    - `ran_stage_prompt`: `stage: implement`, `by: subagent`.
    - `used_stage_skill`: `stage: implement`,
      `skills: [stage-prompt, stage-subagent]`.
    - `nonce_in_artifact`, as A3.
  - No move is asserted, so the records gate cannot add noise.
- **Coverage.** `evals/coverage.py` counts `stage-prompt` and
  `stage-subagent` as covered by A8, with a `PARTIAL` entry saying a run takes
  one route or the other, so one run measures only one of them.
- **Stale text updated:**
  - the docstring at `evals/grade.py:17-25`;
  - the `ran_stage_prompt` description at `evals/evals.json:60`;
  - the A-case notes at `evals/evals.json:249`, `:295` and `:341` ("TCW 3.0
    has no skill that injects a stage's text");
  - the docstring at `tests/test_eval_grading.py:822-826`;
  - the exclusion reasons at `evals/coverage.py:40-45`.
- **Mutation checks.** Every new or changed assertion is mutation-checked,
  as the agent guide requires. Its fixtures are built from the stream shape
  recorded in "Checked while writing this spec", not invented.

### D8. Documentation, manifests and tests that change

- **Manifests.** The plugin manifests' long descriptions list both skills
  (`tests/test_plugin_manifests.py`). Pi needs no change: `package.json`
  loads `./skills/*/SKILL.md` by pattern.
- **`hooks/hooks.json`** gains D4's entry.
  `test_hooks_manifest_wires_one_executable_session_start_script`
  (`tests/test_plugin_manifests.py:205-222`) checks the SessionStart list
  only. A new test checks the PreToolUse entry, and that its script is
  executable.
- **Documentation:**
  - `README.md`'s list of skills, and `docs/guide/work.md` where it describes
    reading a stage (`:612`);
  - `AGENTS.md:20` and `:157-162` (`CLAUDE.md` is a link to it);
  - `docs/development/use-cases.md`, S-2, for the skill, hook and advance
    line;
  - release-note and changelog entries under their `upcoming/` folders.
- **Tests that change:**
  - `tests/test_prompt_fallback.py`: a byte-for-byte snapshot of every
    stage's output, re-captured on purpose for D3, as its docstring requires,
    and recorded as such in the implement round;
  - `tests/test_shipped_text.py`:
    - `SHIPPED` (`:84-118`) gains both skill files;
    - `_placeholder` (`:285-286`) learns `'$name'` and `$name`, so
      `test_every_command_named_in_shipped_text_exists` (`:322`) accepts the
      injection lines;
    - `work-stage` stays a deleted name;
  - `tests/work/test_stage_bookends.py:102` and `tests/work/test_compose.py:220`,
    which call `stage_header` directly, pass the new parameter;
  - `tests/test_dynamic_skill_marker.py` and `tests/test_eval_coverage.py`
    pass with the new skills.

## Abstraction litmus test

No new backend or store operation.

- The skills and the hook only read `tcw work stage prompt`'s output, or
  inspect a command line.
- D3 and D5 change text the CLI prints. It is composed the same way for both
  backends: `cli.py:676-685` for the prompt, and `_report` for every
  backend's move.
- Reading an empty item argument as none is argument parsing in the CLI, in
  front of the model.

## Use cases

- **S-2, which agent harness.**
  - Both skills and the hook are Claude-only conveniences; nothing required
    depends on them.
  - Under Codex and Pi the `!` line and `context: fork` are inert. Each
    skill's fallback says what to do instead.
  - D3 and D5 are CLI output, so every harness and a person read them, and
    neither names a skill except on the plugin-installed condition.
  - "The prompt must stand on its own" still holds.
  - S-2 gains a line naming the two skills, the hook and the advance line.
- **S-6, unattended and automated runs.** These hand stages to subagents,
  where truncation and substitution happened. D2 removes the hand-written
  brief, D6 governs the briefs that remain, D4 refuses the pipe, and A8
  measures the result. A run with no harness reads D3 and D5 and needs
  nothing else.
- **UC-1 to UC-8:** none. The change alters no lookup, store, relation or
  backend. The CLI's two additions appear in every setup alike.

The checklist:

1. **Where does it look for things?** Nowhere new. The skills run `tcw` in
   the agent's folder, and the hook reads only its input.
2. **Whose things does it touch?** None. Nothing writes.
3. **Does it read across projects?** Only as `tcw work stage prompt` already
   does, for another project's item.
4. **Which backends?** Both, alike (litmus section).
5. **Who is it for?** Anyone working a stage. `stage-subagent` returns
   questions rather than assuming a user is present.
6. **Which harness?** Nothing required is Claude-only (S-2 above).
7. **What if it stops halfway?** Nothing writes. A failed command shows its
   error in place of the text, and a broken guard allows the call.
8. **What about the single project?**
   - two sentences on each prompt's first line;
   - one standard-error line per move;
   - one Python start per Bash call under Claude Code with the plugin.
9. **What does an older or newer TCW see?**
   - No file format or key changes.
   - A newer plugin with an older CLI: `stage-prompt` with `inbox` passes
     `''`, which the older CLI refuses with a clear message; every other
     stage works.
   - An older plugin with a newer CLI sees the header and the advance line,
     which name no skill except on the plugin-installed condition.
10. **Does it test the setup it claims?** A8 tests a subagent under Claude
    Code. Criterion 3 (c) tests a teammate with teams enabled, as the probes
    did. Codex and Pi are covered by
    the fallback text and the CLI output, which tests check as text.

## Acceptance criteria

1. **`stage-prompt` file.** `skills/stage-prompt/SKILL.md`:
   - has the front matter D1 lists;
   - contains exactly one line starting with `` !` ``, equal to
     `` !`tcw work stage prompt '$stage' '$item' 2>&1 || true` ``;
   - holds no line of any file in `tcw/work/prompts/`;
   - its fallback section names `head`, `tail`, `sed` and `grep`;
   - it has a section for a saved-file preview.

   Tested in a new `tests/test_stage_skills.py`.
2. **`stage-subagent` file.** `skills/stage-subagent/SKILL.md`:
   - has every front-matter key D2 lists, including `context: fork`,
     `agent: general-purpose`, `background: false`, `metadata.author` and
     `license`;
   - says, before its injection line, that `inbox`, `request`, and a qa a
     person decides are not handed over;
   - its one `` !` `` line is the same as in criterion 1;
   - it contains `$ARGUMENTS`;
   - it says, in one sentence, not to run `tcw work advance` or
     `tcw work discard`.

   Tested in `tests/test_stage_skills.py`.
3. **Injection, recorded live.** With this checkout as the plugin
   (`claude -p --plugin-dir <checkout> --permission-mode acceptEdits
   --output-format stream-json --verbose`, the harness's flags):
   - (a) a main session invoking `tcw:stage-prompt implement <item>`;
   - (b) a subagent invoking it;
   - (c) a named teammate invoking `tcw:stage-subagent implement <item> <note>`;
   - (d) a main session invoking `tcw:stage-prompt inbox`, which receives
     the inbox text.

   (a) to (c) each receive text containing the D3 header sentence,
   `# Stage: implement`, and the stage's closing `tcw work advance` line, and
   (c) also the note.
   For (b) and (c) the text is read from the subagent's transcript file. The
   three results are recorded in the implement round.
4. **Header.** For every stage with instructions, and both backends, the first
   line of `tcw work stage prompt <stage> [<item>]`:
   - contains `This text ran no checks.`;
   - contains `It is N lines long`, where N equals
     `len(stdout.splitlines())`;
   - contains the subagent sentence of D3.

   Tested in `tests/work/test_stage_bookends.py` and
   `tests/work/jira/test_jira_stage_bookends.py`.
5. **Empty stays empty.** A stage the project silenced prints nothing on
   stdout, header included, through the CLI. A new test in
   `tests/work/test_stage_bookends.py`.
6. **Empty item.** `tcw work stage prompt inbox ''` exits 0 and prints the
   same text as `tcw work stage prompt inbox`. `tcw work stage prompt spec ''`
   prints the same as `tcw work stage prompt spec`. Tested.
7. **Guard.** `scripts/stage_prompt_guard.py`, given hook JSON on standard
   input:
   - **refuses** these, with `permissionDecision: deny`:
     - `tcw work stage prompt implement X | head -150`
     - `tcw work stage prompt implement X 2>&1 | sed -n 1,80p`
     - `tcw -C ../p work stage prompt plan X |& grep foo`
     - `cd r && tcw work stage prompt spec X | tail -40`
     - `.venv/bin/tcw work stage prompt implement X | head`
     - `python3 -m tcw work stage prompt implement X | head`
     - `tcw work stage prompt implement X | tee f | head -50`
     - `tcw work stage prompt implement X | cat | head`
   - **allows** these, with no output and exit 0:
     - `tcw work stage prompt implement X`
     - `tcw work stage prompt implement X > /tmp/p.md`
     - `sed -n 1,80p /tmp/p.md`
     - `tcw work show X | head`
     - `tcw work stage prompt implement X | tee /tmp/p.md`
     - `tcw work stage prompt implement X > f && head -150 f`
     - `tcw work comment X <<'MD'` with a body line
       `tcw work stage prompt implement X | head -50`, then `MD`
     - `echo "tcw work stage prompt implement X | head"`
     - non-Bash input
     - invalid JSON
     - an unbalanced quote

   Tested in a new `tests/test_stage_prompt_guard.py`. A further test
   checks the `hooks/hooks.json` entry, and that the script is executable.
8. **Advance line.** After `tcw work advance` moves an item onto a stage with
   instructions:
   - standard error has one line beginning `next: before working the
     \`<stage>\` stage`, naming `tcw work stage prompt <stage> <full id>`,
     and the phrase "where the TCW plugin is installed";
   - stdout is the stage name alone.

   The line also appears when the outcome is `MOVED_WITH_PROBLEM`. After
   `--to inbox` it names `tcw work stage prompt inbox` with no item. No such
   line appears for `--dry-run`, a refused move, an `ERROR`, or a move to
   `completed`. Tested for both backends.
9. **Skill wording.** Each of these lines names `stage-prompt`:
   - `skills/work/SKILL.md` at the places listed under D6;
   - `skills/commands-drive-work-to-completion/SKILL.md:17` and `:24`;
   - `skills/commands-plan-work/SKILL.md:27`;
   - `skills/commands-process-inbox/SKILL.md:16` and `:22`;
   - `skills/extras-triage-issues/SKILL.md:25` and `:45`.

   `skills/work/SKILL.md`'s rule on subagents:
   - names `stage-subagent`;
   - says what a brief holds for an agent with and without the Skill tool;
   - says a brief never carries a file path, a summary or an excerpt in place
     of the text.

   The two procedures name the skill only after "where the TCW plugin is
   installed". The test is stable under rewording: in each file named above,
   every paragraph that contains `tcw work stage prompt` also contains
   `stage-prompt` or `stage-subagent`, except the Document command summary
   blocks.
10. **Reviewer.** `agents/reviewer.md` runs `tcw work stage prompt review`,
    and says to read all of its output without shortening or filtering it.
11. **Grader.** Tests in `tests/test_eval_grading.py`, built from the
    recorded stream shape:
    - `ran_stage_prompt` passes on a `stage-prompt` Skill call followed by
      `Launching skill:`;
    - it passes on a `stage-subagent` call whose result says
      `completed (forked execution)`;
    - it fails when the Skill call's result is an error;
    - it fails when the first argument is another stage;
    - with `by: subagent`, it fails when only events with a null
      `parent_tool_use_id` read the stage;
    - with `empty: true`, it passes on a successful skill load;
    - `used_stage_skill` passes and fails on the same shapes.

    Each is mutation-checked.
12. **A8 and coverage.** `evals/evals.json` has A8 as D7 describes.
    `evals/coverage.py` lists both skills as covered, with the `PARTIAL`
    entry. `tests/test_eval_coverage.py` passes.
13. **Text that said nothing injects.** `AGENTS.md`, the docstring of
    `evals/grade.py`, `evals/evals.json`'s predicate description and
    `evals/coverage.py`'s reasons no longer say that no skill injects the
    stage text.
14. **Guards and manifests.**
    - `tests/test_shipped_text.py`, `tests/test_plugin_manifests.py`,
      `tests/test_dynamic_skill_marker.py` and `tests/test_prompt_fallback.py`
      pass, the last after a deliberate re-capture.
    - Both long descriptions list both skills.
    - `work-stage` is still a deleted name.
15. **Records.** These print records, and `tcw validate` passes:
    - `tcw capabilities show skills/stage-prompt`;
    - `tcw capabilities show skills/stage-subagent`;
    - `tcw capabilities show plugin/refuse-a-shortened-stage-prompt`;
    - `tcw taxonomy show stage-prompt-skill`;
    - `tcw taxonomy show stage-subagent-skill`.
16. **Suite.** The full suite passes when run as CI runs it (`pytest`).

### Coverage

The axes are D1-D8.

| #  | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 |
| -- | -- | -- | -- | -- | -- | -- | -- | -- |
| 1  | `test_stage_skills` | n/a: own file | n/a: the skill holds no header | n/a | n/a | n/a | n/a | n/a |
| 2  | n/a: own file | `test_stage_skills` | n/a | n/a | n/a | n/a | n/a | n/a |
| 3  | live runs (a), (b), (d) | live run (c) | header sentence asserted | n/a: no pipe in a skill | n/a: no move | n/a | n/a: criterion 3 reads transcripts, not the stream | n/a |
| 4  | n/a | n/a | `test_stage_bookends`, Jira twin | n/a | n/a | n/a | `PROMPT_HEADER` kept | `test_prompt_fallback` re-capture |
| 5  | n/a | n/a | new CLI test | n/a | n/a | n/a | `stage_prompt_empty` | n/a |
| 6  | live run (d) | n/a: inbox is refused before loading (D2 item 2) | new CLI test | n/a | n/a | n/a | n/a | n/a |
| 7  | n/a | n/a | n/a | `test_stage_prompt_guard` | n/a | n/a | n/a | hooks.json test |
| 8  | n/a | n/a | n/a | n/a | new advance tests, both backends | n/a | n/a | n/a |
| 9  | names it | names it | n/a | n/a | n/a | new shipped-text test | n/a | n/a |
| 10 | n/a | n/a | n/a | n/a | n/a | shipped-text test | n/a | n/a |
| 11 | n/a | n/a | n/a | n/a | n/a | n/a | `test_eval_grading` | n/a |
| 12 | covered by A8 | covered by A8 | n/a | n/a | n/a | n/a | `test_eval_coverage` | n/a |
| 13 | n/a | n/a | n/a | n/a | n/a | n/a | text checked by hand | `AGENTS.md` |
| 14 | `SHIPPED`, `_placeholder` | same | `test_prompt_fallback` | n/a | n/a | n/a | n/a | manifests, markers |
| 15 | record | record | record changed | record | record changed | records changed | n/a | n/a |
| 16 | suite | suite | suite | suite | suite | suite | suite | suite |

## Risks

- **Claude Code changes injection, forking or argument handling.** Checked
  on 2.1.348 only. D3, D5 and the fallbacks do not depend on it, and A8 is
  the instrument that notices.
- **Arguments reach a shell.** Quoting is the defense, and it held against
  the attempts tried. An argument containing a single quote is the residual
  case. Claude Code's own permission check refused a `${…}` argument; this
  spec does not rely on that. The item reference comes from TCW's board, not
  from outside text.
- **The guard runs on every Bash call.** It is one Python start and one
  search per call. It fails open. A project that pipes the stage prompt on
  purpose, into a script or a file, can use `tee` or a redirect.
- **`stage-subagent` waits.** `background: false` blocks the parent's turn,
  so parallel stage work still uses the harness's own subagent tool and D6's
  rule on briefs.
- **The header grows.** Two sentences on line 1 of every prompt.
- **"Read all of it" is said in several places**: the header, D1's fallback,
  the reviewer and the `work` skill. It is wording, not stage text, but the
  copies could drift.
- **Agents may still ignore the skills.** A8 and the A cases measure that.
- **Windows.** The guard is a `.py` file run by path, which needs a launcher
  on Windows. That belongs to TCW-207 (Windows CI); until then the hook
  fails to start there, which does not block calls.

## Notes

The probe skills and transcripts are disposable scratch files. Criterion 3
repeats the checks that matter against the shipped skills.
