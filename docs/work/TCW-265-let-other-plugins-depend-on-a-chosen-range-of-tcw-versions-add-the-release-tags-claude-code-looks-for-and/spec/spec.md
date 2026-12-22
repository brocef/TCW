# Spec — Release tags other plugins can use, and a guide for their authors

## Capability changes

New: `plugin/depend-on-tcw-from-another-plugin`. Nothing is changed or removed.

## Problem

Claude Code resolves a plugin dependency's version range against git tags named `<plugin-name>--v<version>` in the repository that hosts the plugin ("Tag each release as `<plugin-name>--v<version>`", https://code.claude.com/docs/en/plugins/dependencies.md). `scripts/cut_version.py:316` makes `v<version>` only, so no range finds a TCW release. TCW is listed with a relative path (`"source": "./"` in `.claude-plugin/marketplace.json`), and for such a plugin Claude Code then installs the current copy and refuses to load the dependent plugin when that copy is outside the range. Tried on 2026-12-22: a plugin asking for `~4.3.0` got 4.4.2 and did not load.

Nothing tells the author of such a plugin what to write, or what their users must do first.

## Goals

- From 4.5.0 on, a plugin can name a range of TCW versions and get one in it.
- Its author can set this up from one page.

## Non-goals

- Tags for versions before 4.5.0. Decided by Brian on 2026-12-22.
- A promise that skills keep their names within a major version. Brian decided on 2026-12-22 that a minor version may rename or remove one. The guide says so, and what range follows from it.
- A way to depend on TCW from a Codex or Pi package. Neither harness is known to have one.
- Pushing or publishing. That stays a person's step.

## Design

1. `scripts/cut_version.py` makes two tags on the release commit: `v<version>` and `tcw--v<version>`.
2. A cut is refused before anything is changed when either tag of the new version is there already. Today `git tag` fails after the commit is made.
3. The line a cut ends with names what to push: `git push --atomic origin main v<version> tcw--v<version>`. GitHub starts no workflow when more than three tags are pushed at once, and `--tags` sends every tag that was never pushed. `--atomic` makes the remote take all or nothing.
4. Only `v<version>` publishes. The workflow's `v*` pattern and the pattern `--check` reads do not match `tcw--v<version>`, and a test holds both.
5. `docs/development/releasing.md` says how to add work to a version that was cut and not pushed: both tags move. The general text of the `documentation-sync` skill says to move every tag the cut made.
6. A new guide, `docs/guide/depend-on-tcw.md`, linked from the README's installation section and its list of guides. It covers: the entry in `plugin.json`; the allowlist in the author's `marketplace.json`; the marketplace each user must add; which range to choose, and why; when the `tcw` command arrives; that one machine has one `tcw`; what happens when two plugins want different versions; how to check; and Codex and Pi.

Making the second tag in the release workflow, after the upload to PyPI, was considered. A range could then never choose a version whose command cannot be installed yet. It needs a workflow that may write to the repository, and the same gap of some minutes exists already for anyone who installs from `main`. Not done.

## Abstraction litmus test

No new operation, and no TCW command changes. The tags are made by this repository's own release script, not by TCW.

## Use cases

- S-2 (which harness): dependencies are Claude Code's alone. The guide says what Codex and Pi users do instead.
- S-9 (upgrades): a dependent plugin can hold the TCW plugin at a version, and so the CLI. Added to that section.
- The checklist's other questions do not apply: no project, store, backend or file format is touched.

## Acceptance criteria

1. After a cut of X.Y.Z, `vX.Y.Z` and `tcw--vX.Y.Z` both name the release commit.
2. With `tcw--vX.Y.Z` or `vX.Y.Z` there already, a cut of X.Y.Z exits non-zero, names the tag, and leaves the files, the newest commit and the tags as they were.
3. The cut's output holds the push command of Design 3, and no `--tags`.
4. The tag's prefix is the plugin's name in `.claude-plugin/plugin.json`, and no tag pattern of `.github/workflows/release.yml` matches the tag.
5. `pushed_tags` does not return a `tcw--v` tag that the remote has.
6. With Claude Code, in a separate configuration folder and a clone that has the tag `tcw--v4.5.0` and a later version on `main`: a plugin asking for `~4.5.0` gets 4.5.0, and both plugins load.
7. The guide covers each point of Design 6, and the README links to it twice.

### Coverage

| #   | Design 1 | Design 2 | Design 3 | Design 4 | Design 5 | Design 6 |
| --- | -------- | -------- | -------- | -------- | -------- | -------- |
| 1   | `_assert_cut_is_clean` | n/a: no tag is there | n/a: output | n/a: local | n/a: a document | n/a: a document |
| 2   | n/a: refused | `test_a_cut_whose_tag_is_there_is_refused` | n/a: refused | n/a: local | n/a: a document | n/a: a document |
| 3   | n/a: output | n/a: output | `test_a_cut_names_what_to_push` | n/a: local | n/a: a document | n/a: a document |
| 4   | `test_the_plugin_tag_starts_no_release` | n/a: no cut | n/a: no cut | the same test | n/a: a document | n/a: a document |
| 5   | n/a: reads the remote | n/a: no cut | n/a: no cut | `test_the_pushed_tags_are_the_remotes_newest_first` | n/a: a document | n/a: a document |
| 6   | by hand | n/a: no cut | n/a: no push | n/a: no workflow | n/a: a document | by hand |
| 7   | n/a: a document | n/a: a document | n/a: a document | n/a: a document | by reading | by reading |

## Risks

- Someone pushes `v<version>` and forgets the other tag. Ranges then go on choosing an older version. The printed command names both.
- Claude Code changes the tag format. The guide links to its page.
