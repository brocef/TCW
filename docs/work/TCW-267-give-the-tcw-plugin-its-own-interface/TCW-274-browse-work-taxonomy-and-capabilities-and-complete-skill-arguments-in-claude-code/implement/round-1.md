# Implement round 1

The work is on branch `tcw-274-browse`, in the worktree `.worktrees/tcw-274-browse`. It starts from
`tcw-267-plugin-interface` and is not merged or pushed. This is the first round, so it answers no rejection. The lead
session moves the item by hand, since TCW's own code is under change.

## Open

- **Not tried:** VS Code, the desktop app, a real model and Windows. No program with a window was used.
- **The change that lets the mod's tests run on Windows** is in `tcw-267-plugin-interface` and not in this branch. The
  new tests were not run with it.
- **Which suggestion Tab takes** is the first in the order of `tcw work list`, not the most urgent. The spec does not say
  which it should be.
- **In 2.1.299 and 2.1.325, a term or capability that was opened can start one row down,** so that its title is out of
  sight in the box of six rows. Claude Code seems to bring the element with the keyboard into view. It was not looked
  into, and Page Up was not tried against it.

## What was done, by plan step

- Step 1: **The links of terms** in `tcw taxonomy list` and `search --json` (`2f1517985`).
- Step 2: **The shared parts** (`b60e96f25`): `turns.ts`, `tools.tsx`, the new places.
- Step 3: **What a list holds** (`5f1a7c47e`): `lists.ts`, `tests/test_mod_stages.py`.
- Step 4: **`/tcw-browse` with the work list** (`6cd2b14a9`, `a89e3f95c`): `browse.tsx`.
- Step 5: **Terms and capabilities** (`220a52b4e`, `c4c9b7014`): `records.ts`, `record.tsx`.
- Step 6: **Suggestions** (`494c6214d`, `8cc2ab0f1`, `5550f8fdc`): `suggest.ts`. `494c6214d` was committed with two
  failing tests in `progress.test.ts`, which compared a message that it changed. `5550f8fdc` corrects them.
- Step 7: **The combined change was read.** What it showed is in the commits of step 6.
- Step 8: **Real sessions**, below. They led to `89929d2f6`.
- Steps 9 and 10: **Records and documentation** (`78a3eafbb`, `536d35dc2`), below.
- Step 11: this round.

## Test results

On `536d35dc2`, the last commit before this round, which changes only this item's own documents:

- `python scripts/run_tests.py -j 4`: 11905 passed, 201 skipped in 343 s, exit code 0. The run before it, on `86b6c00b8`,
  had 3 failures, all from the second fault below.
- `python3 scripts/test_mod.py`: validation passed, 987 passed, 0 failed, exit code 0.
- In Python 3.11.18, 264 tests of the files that this item changes or that read its documents passed on `78a3eafbb` with
  this item's documents changed. The whole suite was not run there.
- `tcw validate`: 0 errors, 0 warnings. Prettier: no file to change.

**Breaks on purpose,** each in a copy: 57 different ones in the mod, all run again on the final code, and 3 in `tcw` and
the stage names. A test noticed every one but one. That one started a timer that did nothing, so there was nothing to
notice; with a timer that reads the list, a test fails.

## Real sessions

Simulated terminals on macOS, a local stand-in for the model, and clean settings in a temporary folder, in 2.1.299,
2.1.325 and 2.1.357, the newest installed. "Files" means this checkout's `tcw` in throwaway projects on files. Otherwise a
stand-in prints this repository's saved lists: 224 items, 91 terms and 133 capabilities. At 80x24 in all three versions
unless noted.

| Criterion | Result                                                                                                                                                                                                                                                                                                                                                          |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1         | Met in sessions: `interface` off, outside a project, `claude -p`. No command, no suggestion, no `tcw`.                                                                                                                                                                                                                                                          |
| 2, 3      | Met in sessions, also at 160x50 in 2.1.299 and 2.1.357, with the item of two tags and two blockers.                                                                                                                                                                                                                                                             |
| 4, 5      | Met in sessions, also at 160x50 in 2.1.357.                                                                                                                                                                                                                                                                                                                     |
| 6         | Met by tests, as the spec plans.                                                                                                                                                                                                                                                                                                                                |
| 7         | Met in sessions, on files, with two repositories, then with the parent moved away. Also at 160x50 in 2.1.357.                                                                                                                                                                                                                                                   |
| 8         | Met in sessions, on files.                                                                                                                                                                                                                                                                                                                                      |
| 9         | Met in sessions: a letter shows after 0.05 to 0.09 seconds, with the list that goes with it. At 160x50 in all three versions, and at 80x24 in 2.1.357.                                                                                                                                                                                                          |
| 10        | Met in sessions: each list opens within 0.6 seconds. Also at 160x50 in 2.1.357.                                                                                                                                                                                                                                                                                 |
| 11        | Met in sessions: 10 minutes with each of the three lists open, in each version, without a `tcw`; then `r` on an entry and in an opened term and capability. Opening a capability also reads the terms, once, as rule 5 says. These ran before `89929d2f6`, which touches only how a message is drawn.                                                           |
| 12, 13    | Met in sessions, with the plugin's own skills. A second and a third item after `/tcw:extras-autonomous-work` were seen too. The path of a nested item was given to `tcw work show`, which showed the item.                                                                                                                                                      |
| 14        | Met in sessions, with a `tcw` that takes 8 seconds, and with one that gives no links.                                                                                                                                                                                                                                                                           |
| 15        | Met. TCW-270's 4 and 6, `/tcw-questions` and `/tcw-progress` were tried again in all three versions, and at 160x50 in 2.1.357. Its 15, and that nothing here submits, fills or sends, is held by `claude plugin validate` and the tests. In the older two, the box shows only the first five of the 20 items to pick; the 16th still opens after Down 15 times. |
| 16        | Met by a test.                                                                                                                                                                                                                                                                                                                                                  |

**Shown by tests only:** 6 and 16, a circle of parents, a link to a term that is not listed, and a late answer after the person
went elsewhere. **Shown by sessions only:** that a letter scrolls the list to its start, and that the keyboard is where the
pane says.

## Faults found in step 8 to 10

1. **A long message hid the list in the box of six rows.** When a parent project is missing, or there is no work store,
   `tcw`'s message took four or five of the six rows. The field or the entries were out of sight, and in a project without a
   work store so were the names of the other two lists. The message now takes one row at the top and stands whole after the
   entries (`89929d2f6`).
2. **The guide and the new record named `tcw work search`,** which does not exist. The whole suite showed it (`536d35dc2`).

## What the spec or the plan got wrong

The spec has the first four, with their date, and the plan has the rest under "What the building changed".

- **Spec, rule 3:** an arrow before the links said nothing to a reader; it is now "links to". The count needed the word
  "unfinished", and a heading has to say when not all its entries are drawn.
- **Spec, rule 6:** it did not think of a message that fills the small box.
- **Spec, rule 7:** it did not say that an item typed before is not suggested again.
- **Spec, non-goals:** it said that `tcw` can search the text of work items. It cannot.
- **Plan, step 4:** the drawing is in `browse.tsx`, since `./lists` could mean two files.
- **Plan, steps 2, 4 and 5:** the field may not be given back what is typed, no button may come or go before the entries,
  and the line of keys needs the event `ui.focus`.
- **Plan, step 11:** it runs the suite with eight processes. It ran with four, as the lead session asked.

## Accepted by the lead session

- In the box of six rows the line of keys is at the end of the list, so it is often out of sight.
- A letter typed on an entry goes to the prompt. That is Claude Code's own behaviour.

## Records and documentation

- Capabilities `plugin/browse-records-inside-claude-code` and `plugin/complete-skill-arguments`, new, Supported.
  `taxonomy/browse-the-term-forest` names the two fields.
- Taxonomy: the Feature `claude-code-interface` covers lists, terms, capabilities and suggestions, and involves Term and
  Capability.
- Guide-Topic-Change: two sections in `docs/guide/ai-harness.md`, with the table of harnesses; `docs/guide/cli.md` in step 1.
- Skill-Driven-Component: `skills/taxonomy/SKILL.md`, in step 1.
- Public-API: `README.md` and the release notes. Any-Code-Change: the changelog.
- The setting `interface` says in its description that it covers the lists and the suggestions. A test holds that, and
  that the guide names every command of rule 7.
- Not fired: Contributor-Workflow, Documentation-Layout, Jira, Configuration-Key and Project-Setup. No example's README
  shows this output.
