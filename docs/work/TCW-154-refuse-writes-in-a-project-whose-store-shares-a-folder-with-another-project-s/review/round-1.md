---
verdict: accepted
judges: 2
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`), not the agent that wrote the code, over branch `fix/TCW-154` against main, judging implement round 1. Implement round 2, written after it by the coordinating session, closes two of the reviewer's three store-layer notes; it was checked by the coordinating session, and this verdict is recorded against it. Recorded on 2026-12-15.

## Checks run for this round

- **Suite, as CI runs it**, round 1: the reviewer's run from the worktree root: `9405 passed, 118 skipped in 1307.86s`, no failures. Round 2: the coordinating session's run: `9407 passed, 118 skipped in 2319.51s`, no failures.
- **Documentation entries** (`tcw work docs`, read entry by entry; the `documentation-sync` skill itself was not invoked by a subagent): the changelog and release-note entry files, `docs/guide/multi-repo.md`, `docs/development/use-cases.md` (UC-4) and `skills/configure/references/stores.md` answered; jira.md, README, CONTRIBUTING, the examples and SKILL.md reasonably not fired.

## The reproduction

Two scratch parent/child pairs, every file hashed before and after (`.git` left out), with the worktree's `tcw`:

- Capabilities pair: in the child, `capabilities add`, `rm keep-me`, `rename`, `project convert-records --to front-matter` and `taxonomy rename` all exit 3; in the parent, `add` and `rm keep-me` exit 3. No file changed in either. The parent's message names the child's configuration as the cause. Reads still work (`capabilities list` 0, `convert-records --dry-run` 0, `validate` 1 with the same finding as before).
- Work pair: in the child, `work new`, `edit`, `advance`, `discard` and `comment` exit 3, and so does `work new` in the parent; `advance --dry-run` exits 0.

## Acceptance criteria

- **AC 2–20 met**, by `tests/test_shared_store_writes.py` and `tests/serve/test_shared_store_routes.py` and by the reproduction. AC 10: all 48 command leaves declare `stores_written`, matching the spec's table, and the parser walk fails a leaf with none.
- **AC 1 met in substance.** The spec quotes `in project 'chi''s configuration`, which `tests/test_possessive_wording.py` forbids (TCW-132); the code says `in the configuration of project 'chi' (<path>)`. Same meaning; recorded here as the one deviation from the spec's wording.
- Every write path meets the dispatcher's check; all 9 web write routes name their stores; `require_clear` is in every store write method, both work backends' `create` (before the folder or the ticket), `move_object` and `convert_records.run`. `exempt="migrate"` is used nowhere outside migrate. `require_clear` skipping a folder that is not a TCW project cannot bypass the check for a real project: every constructor passes the real project root.
- Speed: within noise (for example `capabilities add` 225 ms on main, 236 ms on the branch).

## Findings

1. **Fixed in implement round 2:** `JiraBackend.set_stage` (advance and discard) had no store-layer check.
2. **Fixed in implement round 2:** adopting a Jira ticket edited the ticket before the item-folder check.
3. **Not changed:** the test that keeps `exempt="migrate"` inside `tcw/migrate/` searches the source text, so an aliased call could slip past it; at run time any reason other than "migrate" is refused.

## Autonomous decisions

- Verdict recorded by the coordinating session on the reviewer's recommendation, in the requester's absence (autonomous run authorised by Brian on 2026-12-15). Findings 1–2 folded in, finding 3 left with the reason above.
