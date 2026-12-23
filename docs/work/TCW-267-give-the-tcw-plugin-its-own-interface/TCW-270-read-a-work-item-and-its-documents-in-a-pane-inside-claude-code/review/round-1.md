---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at `979672974` by a separate read-only agent that did not write the code. The
lead session checked each finding below against the code, and accepts all five.

## Checks

- `python scripts/run_tests.py -j 4`: 11650 passed, 201 skipped in 490 s.
- `python3 scripts/test_mod.py`: 158 passed, 0 failed. `tcw validate`: 0 errors.
- Documentation entries: judged from `tcw work docs`. The `documentation-sync` skill was not
  invoked in this round.
- Not run: the web app's tests, Python 3.11, Windows, and interactive sessions.

## What implement must do

1. **Requests and comments must keep their lines** (`hooks/mod/texts.ts:59-61`). Text typed in
   Jira's editor reaches the pane without list marks or code fences, one entry per line
   (`_block_text`, `tcw/work/jira/mapping.py:75`). Joining lines runs a list, a code block or
   a table together, so the ticket's requirements lose their boundaries. Join only documents.
2. **Two documents lack `key`:** the record a `generate` script gets, in
   `skills/configure/references/work.md:373`, and "What a work item's record adds" in
   `docs/guide/cli.md`.
3. **Two patterns can hold up a prompt or a tool result.** The web address pattern
   (`hooks/mod/mentions.ts:32`) takes time that grows with the square of an unbroken run of
   letters: 40,000 characters took 0.92 s. The `tcw` command pattern (`hooks/mod/items.ts:38`)
   doubles with each option: 26 took 3.6 s.
4. **A link of the form `[TCW-1]`, with its address on a later line, is replaced** by the
   mod's own link. Rule 6 says existing links are left alone. An ID in `<code>` also gets a
   title.
5. **`hooks/mod/terminals.ts` says each terminal "was seen to work".** They were imitated by
   environment variables.

## Criteria

| #   | Result                | Evidence                                                                        |
| --- | --------------------- | ------------------------------------------------------------------------------- |
| 1   | not checkable here    | Seen in implement round 1; neither manifest changed since                       |
| 2   | not checkable here    | The same                                                                        |
| 3   | met                   | `register.tsx:15-28`, `project.ts:16`, `register.test.ts:82-124`                |
| 4   | met by tests          | `pane.test.ts:107,223,237`; the screens are in the round; desktop app not seen  |
| 5   | met by tests          | `pane.test.ts:211`; the click is in the round                                   |
| 6   | met                   | `picker.test.ts:101,137`                                                        |
| 7   | met for what it names | `replies.test.ts`; finding 4 is outside its wording                             |
| 8   | met                   | `replies.test.ts`                                                               |
| 9   | met                   | `tests/work/test_item_files.py`                                                 |
| 10  | met                   | All 217 items here have the right key                                           |
| 11  | met                   | `tcw work path` with the network blocked; `pane.test.ts:334,357`                |
| 12  | met by tests          | `items.test.ts:52`, `pane.test.ts:253`; the 10 minutes are in the round         |
| 13  | met by tests          | `tcw.test.ts`, `pane.test.ts:382`; the real 4.4.2 is in the round               |
| 14  | met                   | `parts.test.ts:17`, `pane.test.ts:265`                                          |
| 15  | met                   | `scripts/test_mod.py`, `tests/test_plugin_manifests.py`                         |

The records match the code, except that `plugin/read-an-item-inside-claude-code` says too
much about links and code until finding 4 is fixed.

## Belongs to a separate change

- After `/cd` into another TCW project, the list of items stays the old project's until a
  `tcw` command changes an item.
- `tcw work show` prints Jira lists and code blocks without their marks. That is older than
  this change.
