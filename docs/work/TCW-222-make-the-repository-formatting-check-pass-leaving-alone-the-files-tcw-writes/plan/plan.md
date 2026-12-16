# TCW-222 plan

Work on branch `fix/TCW-222`, in its own worktree with its own `.venv` and
`node_modules`.

## Steps

1. **Leave the files that are not hand-written out of the check.** Change
   `.prettierignore`: add the lines the spec's Design 1 lists, under three
   commented groups (files TCW writes; recorded data; history, personal file
   and upcoming entries), and, after review round 1, the text TCW prints or
   ships to agents (`tcw/work/prompts/`, `tcw/work/procedures/`, `skills/`).
   Done when `pnpm prettier --check .` lists only the hand-written documents
   the spec's kind 5 names.
2. **Format the hand-written files.** Run `pnpm prettify` and commit the
   result. Done when `pnpm prettify:check` and `pnpm typecheck` exit 0 and
   `git diff -w` shows no word changed (spec criteria 1-3).
3. **Prove nothing else moved.** Run the Python suite as CI runs it, `pnpm
   test`, `pnpm lint`, `pnpm exec tsc --noEmit`. Done when all pass.

## Documentation Sync

- `CONTRIBUTING.md` [Contributor-Workflow-Change]: fires. Under "Running the
  tests", say that the formatting check leaves out the files TCW writes and
  recorded test data, that `.prettierignore` lists them with the reason, and
  not to format them by hand.
- `docs/changelogs/upcoming/<folder>.md` [Any-Code-Change]: an `## Internal`
  entry for this item.
- `docs/release-notes/upcoming/<folder>.md` [Public-API]: does not fire; no
  user sees a change.
- `README.md`, the guides, `examples/*/README.md`: their text is
  reformatted by step 2, but what they say does not change; no entry fires.
- `docs/development/documentation.md` [Documentation-Layout-Change]: does not
  fire; no Markdown file is added or moved.
- All other entries: do not fire.

## Verification

- Spec criterion 5, which no test covers: in a scratch copy of the branch,
  run `tcw work new` (filesystem backend) and `tcw capabilities add`, then
  `pnpm prettify:check`; it must still pass.
- Read a few formatted guides in a Markdown preview (QA plan item 2).
