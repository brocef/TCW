# Implement round 1

Worked by the coordinating session of the bug run, on branch `fix/TCW-222`
in its own worktree (own `.venv` and `node_modules`), commits 56cdc6f4 and
92e1786c, made from main at 581babe8.

## What was done

1. `.prettierignore`: left out every `tcw-*.yaml`, `docs/work/`,
   `docs/capabilities/`, `docs/taxonomy/`, `examples/**/docs/`,
   `examples/**/.tcw/`, the recorded test data (`tests/fixtures/`,
   `tests/migrate/data/`, `tests/migrate/golden/`,
   `tests/work/jira/recorded/`, `evals/assets/`), `docs/development/history/`,
   `.claude/settings.local.json` and both `upcoming/` folders.
2. `pnpm prettify` over the 47 files left; committed.
3. The link check's `FENCE` (`tests/test_docs_describe_3_0.py`) learned
   four-backtick fences, which prettier had opened in the 2.8 to 3.0.0
   upgrade guide; a test for it, checked to fail on the old pattern.
4. `CONTRIBUTING.md` paragraph and the changelog entry.

## Checks

`pnpm prettify:check`, `pnpm typecheck`, `pnpm lint`, `pnpm exec tsc
--noEmit`, `pnpm test`: all pass. The documentation tests pass after step 3.
