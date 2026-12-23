---
verdict: accepted
judges: 5
---

# Review round 5

The same separate reviewer checked implement round 5, at `5fda21117`, and found nothing that has to change before a person
tests this. The lead session agrees.

## Checks

- `python scripts/run_tests.py -j 2`, with `main` merged, at `9590a1a10`: 11885 passed, 201 skipped.
- `python3 scripts/test_mod.py`: 833 passed. `tcw validate`: 0 errors.
- Real sessions in simulated terminals, with a stand-in for the model: the finding of round 4 in 2.1.357, and a move back
  with `-C` in 2.1.299, by the reviewer; the finding of round 4 also in 2.1.299, by the lead session.
- The reviewer found one break unnoticed, of a worktree below the project's folder. The test now covers it.
- Documentation entries: the changelog now names the reading of the item itself. The guide, the release note, the use cases,
  the capability and the taxonomy say what the code does. No other entry applies to rounds 2 to 5.

## Criteria

- **1 to 12, 15, 17:** met, by the reviewer's own sessions at round 1. 11 ran for two minutes each, not ten. 4 was run again after
  the changes of rounds 2 to 5, which touch nothing else but the small points of round 1.
- **13:** met for criteria 2, 4, 5 and 7 as far as they ran in 2.1.299.
- **14:** met. **18 and 19:** met by tests, as the spec plans. **16:** withdrawn.

## Known limits

They are in `implement/round-4.md` and `round-5.md`, and in review round 4. Each needs two or three unlikely things at once.

## Not tried

VS Code, the desktop app, Windows, a real model, a real Jira project, teammates, a computer that sleeps, and a Claude Code
folder shared with a container.
