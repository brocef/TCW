# Plan — Give the TCW plugin its own interface in Claude Code

TCW-267 is delivered by five child items, each with its own spec, plan, review
and qa. This plan gives their order, the files each is expected to touch, and
what the parent checks at the end. A child's own plan may name other files. It
may not change a shared decision (D1 to D8 in the spec) without returning
TCW-267 to its spec stage.

**Changed 2026-12-22:** TCW-269 left this item at the requester's word, so there is
no step 1. The other steps keep their numbers.

## Children and order

| Step | Item    | Spec's name               | Waits for        |
| ---- | ------- | ------------------------- | ---------------- |
| 2    | TCW-270 | C2                        | nothing          |
| 3    | TCW-271 | C3                        | TCW-270          |
| 4    | TCW-272 | C4                        | TCW-270          |
| 5    | TCW-273 | C5, the text form         | TCW-270          |
| 6    | TCW-274 | C6                        | TCW-270          |
| 6a   | TCW-281 | C3, answering in the list | TCW-271          |
| 6b   | TCW-282 | C5, the list              | TCW-272, TCW-273 |

The waits are recorded as blockers on the items. Steps 3, 4, 6, 6a and 6b all
add to the mod, so they run one after another. Step 5 changes no mod code since TCW-282 was split from it
on 2026-12-22, so it can run beside any of them.

### Step 2. TCW-270: the mod and its reading pane

The riskiest step, so it is taken in three parts, each leaving the tests passing:

1. **Check other hosts before writing the mod.** Done on 2026-12-22, and recorded in
   TCW-270's spec. Older Claude Code versions are not affected. Codex rejects
   `hooks/hooks.json` if it names a mod, so D8 now gives the mod its own file.
2. **Change** `tcw/work/record.py`, `tcw/work/layout.py` and `tcw/work/cli.py`: the
   `documents` list in `tcw work show --json`, with tests in both backends, and
   with a store in a second repository.
3. **Create** `hooks/mod/register.tsx`, its tests beside it, and the declarations of
   the values it keeps. **Create** `hooks/claude-code.json` to name it. **Change** `.claude-plugin/plugin.json` to point to that file and to add the setting that turns it off. **Change**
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
  with tests that use a simulated clock for the 10-second reading of Claude Code's list of
  sessions and the 24-hour limit. The call that reads the list comes with TCW-271, which needs it
  first. **Change** `hooks/mod/register.tsx`. _Changed 2026-12-23 with D4._
- **Done when** acceptance criteria 5 and 6 hold.

### Step 5. TCW-273: choices

- **Change** `tcw/work/config.py` and `tcw/config_keys.py` for `work.choices`, and
  `tcw/work/cli.py` to print a choice as text and as JSON.
- **Change** `skills/extras-autonomous-work/SKILL.md`,
  `skills/commands-drive-work-to-completion/SKILL.md` and
  `tcw/work/procedures/audit-backlog.md` to use the three shipped choices.
- **Done when** acceptance criterion 7 holds for the text form. TCW-282 draws the list, and holds the
  rest.

### Step 6. TCW-274: browsing and suggestions

- **Create** the three lists and the argument suggestions under `hooks/mod/`.
  **Change** `hooks/mod/register.tsx`.
- **Done when** acceptance criterion 8 holds.

### Step 7. Check the whole, on TCW-267

- Run acceptance criteria 2 to 10 again on the combined result, since steps 3 to 6
  change one file and can break each other's work.
- Review the combined difference of all five children as one change.
- Run the QA plan posted on TCW-267.

## Documentation Sync

Each child answers its own entries at the end of its implement stage. Expected:

| Entry                                     | TCW-270 | TCW-271 | TCW-272 | TCW-273 | TCW-274 |
| ----------------------------------------- | ------- | ------- | ------- | ------- | ------- |
| `README.md`                               | yes     | no      | no      | no      | no      |
| `CONTRIBUTING.md`                         | yes     | no      | no      | no      | no      |
| `docs/development/documentation.md`       | no      | no      | no      | no      | no      |
| `docs/guide/jira.md`                      | no      | no      | no      | no      | no      |
| `docs/guide/ai-harness.md`                | yes     | yes     | yes     | yes     | yes     |
| `docs/guide/work.md`                      | yes     | no      | no      | yes     | no      |
| `docs/guide/configuration.md`             | no      | no      | no      | yes     | no      |
| `docs/release-notes/upcoming/<folder>.md` | yes     | yes     | yes     | yes     | yes     |
| `docs/changelogs/upcoming/<folder>.md`    | yes     | yes     | yes     | yes     | yes     |
| `examples/<setup>/README.md`              | no      | no      | no      | yes     | no      |
| `skills/configure/references/work.md`     | no      | no      | no      | yes     | no      |
| `docs/development/use-cases.md`           | no      | no      | yes     | no      | no      |

- `README.md` (TCW-270) says that the plugin now runs code inside Claude Code, and
  how to turn it off. `CONTRIBUTING.md` (TCW-270) says how to run the mod's tests.
- TCW-273 also changes the two skills that step 5 names.

## Verification

What the tests cannot show, and how it is checked:

- **How the mod looks and responds to keys:** run it in a terminal at 80 columns
  and at full width, with and without fullscreen display mode, and in the desktop
  app. Put the screenshots in the implement round.
- **Older Claude Code versions and Codex:** by hand, with the versions recorded.
- **The mod's own tests:** `claude plugin test` needs Claude Code, which CI does not
  install. TCW-270 decides whether CI should. Until then they are run by hand, and
  the implement round gives their output.
- **An idle session in a Jira project starts no `tcw` process:** watch the running
  processes for 10 minutes.

### Every acceptance criterion and its step

| Criterion | 2   | 3   | 4         | 5    | 6   | 7   | 8   | 9    | 10  |
| --------- | --- | --- | --------- | ---- | --- | --- | --- | ---- | --- |
| Step      | 2   | 3   | 2, then 7 | 2, 4 | 4   | 5   | 6   | 2, 7 | 2   |
