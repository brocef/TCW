## Internal

- `pnpm typecheck` passes again: its formatting step, `pnpm prettify:check`,
  failed on 528 files (TCW-222). `.prettierignore` now leaves out the files
  TCW writes (`**/tcw-*.yaml`, `docs/work/`, `docs/capabilities/`,
  `docs/taxonomy/`), the example projects tests run against
  (`examples/**/docs/`, `examples/**/.tcw/`), the text TCW prints or ships to
  agents (`tcw/work/prompts/`, `tcw/work/procedures/`, `skills/`), whose
  structure prettier changes, recorded test data (`tests/fixtures/`,
  `tests/migrate/data/`, `tests/migrate/golden/`,
  `tests/work/jira/recorded/`, `evals/assets/`), the upcoming changelog and
  release-note entries, `docs/development/history/` and
  `.claude/settings.local.json`. The hand-written documents left (README,
  AGENTS.md, the guides and upgrade guides, `evals/evals.json`, a few notes)
  were formatted once, changing layout only; one code block in the 2.8 to
  3.0.0 upgrade guide keeps its three-backtick fence under a
  `<!-- prettier-ignore -->` comment.
- `tests/test_doc_samples.py` accepts a blank line between a
  `<!-- tcw-example: <folder> -->` marker and its fence, which is how
  prettier lays them out; `examples/README.md` says so.
