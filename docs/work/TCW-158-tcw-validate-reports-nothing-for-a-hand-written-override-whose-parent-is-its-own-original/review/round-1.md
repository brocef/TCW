---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`), not the agent that wrote the code, over branch `fix/TCW-158` against main. Recorded by the coordinating session of the autonomous bug run on 2026-12-15.

## Checks run for this round

- **Suite, as CI runs it:** the coordinating session's run from the worktree root after the code commit: `9297 passed, 115 skipped in 1387.53s`, no failures; the reviewer confirmed only the round was committed after it, and ran the three touched test files: `184 passed`. After the one-phrase guide change folded in below, the documentation tests (`-k "guide or docs"`): `1612 passed, 3 skipped`.
- **Documentation entries** (`tcw work docs`, read entry by entry; the `documentation-sync` skill itself was not invoked by a subagent): the guide topic files and the changelog and release-note entry files are written; skills, README and examples need no change; Project-Setup-Change did not fire.

## Acceptance criteria

All nine met; scenarios run by the reviewer in scratch parent/child projects with the worktree's `tcw`:

1. A hand-written capability override whose parent is its own original: `error: … parent names the object itself`, exit 1, and no dangling-parent line.
2. A parent naming a grandparent's copy (three levels): an error, by test.
3. The same for a taxonomy override: error, exit 1.
4. An ordinary override with a different parent: 0 errors.
5. A same-path parent in an unrelated project is not "itself"; a project not on this machine gives the usual lookup error.
6. `taxonomy add --flat --parent` naming the inherited term: exit 2, nothing written.
7. An override added with no `--parent`: written, and validate exits 0.
8. The existing `set --parent` and tree-parent tests pass.
9. The guide's table row names the override case.

The implementer's correction to the spec is right: `taxonomy add` **without** `--flat` also wrote the bad override (`_holds` is false for another project's term, so the path falls back to the inherited one), and the fix refuses both forms.

The new rule cannot hide a real problem: it fires only when the parent has the same path and is in `chain(id_path)`, so the parent exists by construction (a missing same-path parent still gives `dangling parent ref`); other parents go through the old check; loop detection is untouched. The refusal comes before any write.

## Findings

- **Folded in:** the guide bullet in `docs/guide/taxonomy-and-capabilities.md` now says "the inherited term itself, or any copy of it further up", as the records already do.
- Not changed (minor): `add` calls `self.chain(full)` without the `_or_empty` guard, but `inherited_at` reads the same view first, so a broken source fails there already; the `_chain_or_empty` guard has no reachable failing path, as round 1 says.

## Autonomous decisions

- Verdict recorded by the coordinating session on the reviewer's recommendation, in the requester's absence (autonomous run authorised by Brian on 2026-12-15). No finding rejected; one guide phrase folded in.
