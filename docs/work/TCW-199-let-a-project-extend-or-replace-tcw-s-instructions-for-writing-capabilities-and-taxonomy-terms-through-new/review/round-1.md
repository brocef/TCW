---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed.** A separate read-only agent (`tcw:reviewer`) that did not
write the code, given this stage's instructions, the spec, the plan, the
implement round and `capabilities.yaml`. It worked from the worktree's own
environment, ran 21 targeted test files (1122 passed), `tcw validate` (clean),
checked links and anchors in the 34 changed Markdown files (0 problems), and
exercised the commands by hand in scratch projects. The worktree was unchanged
at the end. It recommended `rejected` for three small fixes; the author
verified each finding, made the fixes, and records the verdict as `accepted`
below, as this project does for a small fix found at review.

## Acceptance criteria

| AC | Result | Evidence |
| -- | ------ | -------- |
| 1 | met | `test_c1`, and by hand in a fresh project |
| 2 | met | by hand outside any project: packaged text, exit 0 |
| 3 | met | `test_c3` |
| 4 | met | `test_c4` for both axes and for a work procedure; `test_compose` expects `"axis": "work"` |
| 5 | met | `tcw taxonomy procedure nope`: exit 2, "expected one of create" |
| 6 | met | `test_c6`; by hand with `-C` a relative and an absolute folder |
| 7 | met | by hand: a `note:` for the local file, the user-wide file and the variable |
| 8 | met | `test_c8` |
| 9 | met, with a spec defect | Every malformed case is reported with its key path and stops `tcw <axis> list` (exit 1); a missing `file:` passes validate and fails the command naming it. An empty list and a blank `blob` are **accepted**, not refused: that is what `work.procedures` does, and Design 1.6's claim that a work procedure refuses them was wrong. The code follows the rule Design 1.1 governs by, the work procedures' behavior. |
| 10 | met | `test_c10`, and by hand |
| 11 | met | `test_c11` hashes the tree |
| 12 | met | `test_c12`; by hand, a Jira project without credentials prints the text, exit 0 |
| 13 | met | `tcw project config` names each packaged file |
| 14 | met | `test_c14` for a missing, empty and stray file, both axes |
| 15 | met | both skills read; `test_create_skills` c15 |
| 16 | met, as amended | The implement prompt names the two commands rather than the skills (60-line limit, works without the plugin). Every other Design 5.3 file names its skill. |
| 17 | met | both setup references name the command |
| 18 | met, as amended | The keys are documented in `skills/configure/references/work.md`, beside `work.procedures`, not `stores.md`; `personal.md` and the guide link there. The guide's sentence sits under "Stages and their bindings", next to the `work.procedures` paragraph, rather than "Your own files in `.tcw/`". |
| 19 | met | B14 and B15 exist; the Design 7 tests pass; full suite below |
| 20 | met | six new records `Supported`, both Features present, `tcw validate` clean |

## Records

Every path in `capabilities.yaml` exists and describes the code, with one
correction made at this review: `work/configure-procedures`, which this item
changes, said three things the code does not do — that `tcw validate` refuses
an empty list and a `file:` that does not exist, and that a mistake in the
block never stops reading the board. All three were confirmed false in a scratch
project (both pass validate; `command:` in a procedure list makes
`tcw work list` exit 1). The sentences predate this change and are probably
what misled Design 1.6. The record now says what happens.

## Fixes made at this review

- `docs/capabilities/work/configure-procedures/description.md`: the three
  false sentences, as above.
- `tcw/config.py`: the comment on `Config.jira` had moved onto the new
  `axis_procedures` field; it is back.
- The changelog entry says `TCW_HOOK_AXIS` reaches every stage and work
  procedure too, not only the new lists.

## Findings accepted without a change

- The packaged capability text says "As a user, I …", which Design 3.2 did not
  list among its moved conducts. It is how records are written and harmless.
- Two small nuances left the axis skills: that `Missing` is written down "so it
  is not forgotten", and that users do not interact with vocabulary directly.
  The rules they belonged to are kept, in the new skills' fixed rules.
- `skills/configure/SKILL.md`'s `when_to_use` names `work.procedures` and not
  the new lists. The configure reference documents them; the spec did not ask
  for this.
- `test_c7` asserts the note for the local file but not the user-wide one, and
  `test_c9` does not cover a duplicate reference or an unknown id stopping
  `list`. Both were checked by hand; no follow-up item is needed.

## Checks run for this verdict

- **Suite:** bare `pytest` from the worktree's environment on `44e4a8ce`, which holds
  the review fixes: **9439 passed, 115 skipped**, 0 failed.
- **documentation-sync:** every entry of `tcw work docs` evaluated against the
  whole change, as listed in the implement round; the review fixes change one
  record, a comment and the changelog entry, which fire nothing new.
