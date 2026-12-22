# Plan — Give the TCW plugin its own interface in Claude Code

TCW-267 is delivered by six child items, each with its own spec, plan, review
and qa. This plan gives their order, the files each is expected to touch, and
what the parent checks at the end. A child's own plan may name other files. It
may not change a shared decision (D1 to D8 in the spec) without returning
TCW-267 to its spec stage.

## Children and order

| Step | Item    | Spec's name | Waits for        |
| ---- | ------- | ----------- | ---------------- |
| 1    | TCW-269 | C1          | nothing          |
| 2    | TCW-270 | C2          | nothing          |
| 3    | TCW-271 | C3          | TCW-269, TCW-270 |
| 4    | TCW-272 | C4          | TCW-270          |
| 5    | TCW-273 | C5          | TCW-270          |
| 6    | TCW-274 | C6          | TCW-270          |

The waits are recorded as blockers on the items. Steps 1 and 2 share no file and
may run at the same time. Steps 3 to 6 all add to the mod, so they run one after
another, in this order.

### Step 1. TCW-269: titles, summaries and question numbers

- **Change** `tcw/work/resolve.py`: add the rule once, where a stage's text is put
  together, beside `stage_header` and `stage_footer`. It cannot go into the files in
  `tcw/work/prompts/`: `test_each_prompt_is_at_most_60_lines_for_each_backend`
  caps each at 60 lines, and spec, plan, implement and review already have 60 in
  Jira mode. Adding it once also reaches a project that replaces TCW's text.
- **Change** `skills/work/SKILL.md`: the same rule, for work outside a stage.
- **Test** in `tests/test_shipped_prompts.py`: the rule is printed for request,
  spec, plan, implement, review and qa in both backends, and for a stage whose
  text a project replaced.
- **Done when** acceptance criterion 1 holds.

### Step 2. TCW-270: the mod and its reading pane

The riskiest step, so it is taken in three parts, each leaving the tests passing:

1. **Check an older Claude Code before writing the mod.** Install a throwaway
   plugin, whose hook file holds a shell hook and a mod, in a Claude Code older
   than 2.1.287, with its own configuration folder. If the shell hook does not
   run, stop and return TCW-267 to spec: D8 is wrong, and the mod may need a
   plugin of its own.
2. **Change** `tcw/work/record.py`, `tcw/work/layout.py` and `tcw/work/cli.py`: the
   `documents` list in `tcw work show --json`, with tests in both backends, and
   with a store in a second repository.
3. **Create** `hooks/mod/register.tsx`, its tests beside it, and the declarations of
   the values it keeps. **Change** `hooks/hooks.json` to name it, and
   `.claude-plugin/plugin.json` to add the setting that turns it off. **Change**
   `tests/test_plugin_manifests.py` to hold that both shell hooks are still there,
   that the mod's source holds no `$.prompt.submit`, `$.session.send` or
   `--dry-run`, and that `package.json` lists nothing new under `dependencies`.

- **Done when** acceptance criteria 2, 4, 9 and 10 hold, and criterion 5's idle
  check passes for the reading pane.

### Step 3. TCW-271: open questions

- **Create** the question list under `hooks/mod/`, with tests for numbering, for
  resuming, and for two agents adding questions at once. **Change**
  `hooks/mod/register.tsx`.
- **Measure** how often an agent asks in prose instead, over at least ten sessions,
  and put the result in the implement round.
- **Done when** acceptance criterion 3 holds.

### Step 4. TCW-272: progress

- **Create** the progress view and the shared session entries under `hooks/mod/`,
  with tests that use a simulated clock for the 3-minute and 24-hour limits.
  **Change** `hooks/mod/register.tsx`.
- **Done when** acceptance criteria 5 and 6 hold.

### Step 5. TCW-273: choices

- **Change** `tcw/work/config.py` and `tcw/config_keys.py` for `work.choices`, and
  `tcw/work/cli.py` to print a choice as text and as JSON.
- **Change** `skills/extras-autonomous-work/SKILL.md`,
  `skills/commands-drive-work-to-completion/SKILL.md` and
  `tcw/work/procedures/audit-backlog.md` to use the three shipped choices.
- **Create** the list under `hooks/mod/`.
- **Done when** acceptance criterion 7 holds.

### Step 6. TCW-274: browsing and suggestions

- **Create** the three lists and the argument suggestions under `hooks/mod/`.
  **Change** `hooks/mod/register.tsx`.
- **Done when** acceptance criterion 8 holds.

### Step 7. Check the whole, on TCW-267

- Run all ten acceptance criteria again on the combined result, since steps 3 to 6
  change one file and can break each other's work.
- Review the combined difference of all six children as one change.
- Run the QA plan posted on TCW-267.

## Documentation Sync

Each child answers its own entries at the end of its implement stage. Expected:

| Entry                                     | TCW-269 | TCW-270 | TCW-271 | TCW-272 | TCW-273 | TCW-274 |
| ----------------------------------------- | ------- | ------- | ------- | ------- | ------- | ------- |
| `README.md`                               | no      | yes     | no      | no      | no      | no      |
| `CONTRIBUTING.md`                         | no      | yes     | no      | no      | no      | no      |
| `docs/development/documentation.md`       | no      | no      | no      | no      | no      | no      |
| `docs/guide/jira.md`                      | no      | no      | no      | no      | no      | no      |
| `docs/guide/ai-harness.md`                | yes     | yes     | yes     | yes     | yes     | yes     |
| `docs/guide/work.md`                      | no      | yes     | no      | no      | yes     | no      |
| `docs/guide/configuration.md`             | no      | no      | no      | no      | yes     | no      |
| `docs/release-notes/upcoming/<folder>.md` | yes     | yes     | yes     | yes     | yes     | yes     |
| `docs/changelogs/upcoming/<folder>.md`    | yes     | yes     | yes     | yes     | yes     | yes     |
| `examples/<setup>/README.md`              | no      | no      | no      | no      | yes     | no      |
| `skills/work/SKILL.md`                    | yes     | no      | no      | no      | no      | no      |
| `skills/configure/references/work.md`     | no      | no      | no      | no      | yes     | no      |
| `docs/development/use-cases.md`           | no      | no      | no      | yes     | no      | no      |

- `README.md` (TCW-270) says that the plugin now runs code inside Claude Code, and
  how to turn it off. `CONTRIBUTING.md` (TCW-270) says how to run the mod's tests.
- TCW-273 also changes the two skills that step 5 names.

## Verification

What the tests cannot show, and how it is checked:

- **How the mod looks and responds to keys:** run it in a terminal at 80 columns
  and at full width, with and without fullscreen display mode, and in the desktop
  app. Put the screenshots in the implement round.
- **The older Claude Code** (step 2, part 1): by hand, with the version recorded.
- **The mod's own tests:** `claude plugin test` needs Claude Code, which CI does not
  install. TCW-270 decides whether CI should. Until then they are run by hand, and
  the implement round gives their output.
- **An idle session in a Jira project starts no `tcw` process:** watch the running
  processes for 10 minutes.

### Every acceptance criterion and its step

| Criterion | 1   | 2   | 3   | 4         | 5    | 6   | 7   | 8   | 9    | 10  |
| --------- | --- | --- | --- | --------- | ---- | --- | --- | --- | ---- | --- |
| Step      | 1   | 2   | 3   | 2, then 7 | 2, 4 | 4   | 5   | 6   | 2, 7 | 2   |
