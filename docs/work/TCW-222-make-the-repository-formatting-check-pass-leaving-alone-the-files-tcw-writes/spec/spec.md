# TCW-222 spec: make the repository formatting check pass, leaving alone the files TCW writes

## Capability changes

None. This changes how the repository's own files are laid out and which files
its formatting check reads; no command, no file TCW writes, and no text TCW
prints changes.

## Problem

`package.json` runs `pnpm prettify:check` (`prettier --cache --check .`) as the
first half of `pnpm typecheck` (`"typecheck": "pnpm run prettify:check && tsc
--noEmit"`). On main at 607117bd the check reports 528 files, so
`pnpm typecheck` has failed as a whole for a long time and reviews of web
items have had to call it "met in intent". The check began in 1c74c508
("style: establish repository formatting"); `.prettierignore` already leaves
out dependencies, build output, caches, `docs/work/completed/`,
`docs/work/discarded/` and the released `v*.md` notes.

The 528 files are of four kinds:

1. **Files TCW writes** (about 400): every `tcw-*.yaml` (work item,
   capability, taxonomy, config, manifest, migration records), the documents
   and comments in `docs/work/`, capability and taxonomy `description.md`
   files under `docs/capabilities/` and `docs/taxonomy/`, and the same trees
   inside `examples/`. TCW writes YAML lists without indenting them (for
   example `docs/capabilities/capabilities/configure-the-capabilities-store-location/tcw-capability.yaml`
   lines 6-7, `- tcw.taxonomy/store`), and prettier indents them by four
   spaces, so the next save by TCW would undo any formatting.
2. **Recorded data** read or compared as written: `tests/work/jira/recorded/`
   (Jira responses), `tests/migrate/golden/`, `tests/migrate/data/`,
   `tests/fixtures/`, and `evals/assets/`, whose `__NONCE__` markers
   (`evals/assets/blast-radius.md`) prettier would rewrite as bold.
3. **Other changes' entry files** in `docs/changelogs/upcoming/` and
   `docs/release-notes/upcoming/`, which CLAUDE.md says no other change may
   edit, and the archived `docs/development/history/`, plus the personal
   `.claude/settings.local.json`.
4. **Text TCW prints or ships to agents**: the stage prompts and
   procedures under `tcw/work/` (printed by `tcw work stage prompt` and
   `tcw work procedure`) and the plugin's skills. Prettier changes their
   structure, not just their layout: an indented paragraph leaves its list
   item, a blank line splits a sentence, a blank line after the front
   matter breaks `tests/test_check_versions.py`, and the Jira implement
   prompt passes the 60 lines `tests/test_shipped_prompts.py` allows
   (review round 1).
5. **Hand-written documents**: README, AGENTS.md, the guides, the upgrade
   guides, `tests/cli/` notes, `examples/README.md`,
   `examples/complex/README.md` and `evals/evals.json`.

## Goals

- `pnpm prettify:check` and `pnpm typecheck` pass on main.
- Kinds 1-4 are left out of the check in `.prettierignore`, each with a
  comment saying why, so a later save by TCW, a new work item, a new record
  or a new changelog entry does not make the check fail again.
- Kind 5 is formatted once with the repository's prettier settings.

## Non-goals

- Changing how TCW writes YAML or Markdown.
- Running the formatting check in CI.
- Rewording any document: only prettier's own layout changes.

## Design

1. Add to `.prettierignore`: `**/tcw-*.yaml`, `docs/work/`,
   `docs/capabilities/`, `docs/taxonomy/`, `examples/**/docs/`,
   `examples/**/.tcw/`, `tests/fixtures/`, `tests/migrate/data/`,
   `tests/migrate/golden/`, `tests/work/jira/recorded/`, `evals/assets/`,
   `docs/development/history/`, `.claude/settings.local.json`,
   `docs/changelogs/upcoming/`, `docs/release-notes/upcoming/`,
   `tcw/work/prompts/`, `tcw/work/procedures/`, `skills/`.
   `docs/work/` covers the existing `completed/` and `discarded/` lines, which
   stay as they are.
2. Run `pnpm prettify` once and commit what it changes. The changes are
   table padding, `*word*` emphasis written `_word_`, short JSON arrays on one
   line, and a blank line between each `<!-- tcw-example: ... -->` marker
   and its fence, which `tests/test_doc_samples.py` then accepts. Prettier
   would widen one code fence to four backticks because a line in it holds
   three mid-line (`docs/upgrading/migration-guide-2.8-to-3.0.0.md`, the
   `diff` block of step 12); a `<!-- prettier-ignore -->` comment keeps that
   block as it is, since `tests/test_migration_guide.py` reads it.

Sweep: the whole repository is what `prettier --check .` reads, so the list
above is the sweep; nothing outside it fails after the change.

## Acceptance criteria

1. On the merged result, `pnpm prettify:check` prints "All matched files use
   Prettier code style!" and exits 0, and `pnpm typecheck` exits 0.
2. `git diff --stat` of the change lists no file matched by the new
   `.prettierignore` lines (no file TCW writes, no recorded data, no other
   change's upcoming entry, nothing under `docs/work/` but this item's own
   folder), apart from this item's own changelog entry.
3. `git diff -w` of every formatted Markdown file shows only emphasis
   markers, table rule lengths, list and fence markers: no word added or
   removed. `evals/evals.json` parses to the same value before and after.
4. The Python suite, run as CI runs it, passes; `pnpm test`, `pnpm lint`,
   `pnpm exec tsc --noEmit` pass.
5. After the change, `tcw work new` and a capability added with
   `tcw capabilities add` in a scratch copy leave `pnpm prettify:check`
   passing.

## Risks

- A test or eval that reads a hand-written prompt or skill for an exact
  phrase written with `*...*` would fail; the suite (criterion 4) is the
  check.
- Branches still open (TCW-209) that edit a formatted file will meet a merge
  conflict in its table padding; resolving it is re-running `pnpm prettify`.

## Revised

2026-12-16, after review round 1: the stage prompts, procedures and skills
moved from "format" to "leave out" (kind 4), with the reasons above.
