# Design: a defined home and category for every documentation file

Agreed with the user in chat on 2026-12-10. The children carry it out:
TCW-195 (rules, map, test and moves), TCW-196 (recommend `.tcw/` to users),
TCW-197 (one owner per fact in the guides and skills).

## What each file must make clear

- **Audience:** users of TCW, or contributors to this repository; and whether
  the reader is a person, an agent, or both.
- **Purpose:** instructions, reference, rules, a record, or text fed to an agent.
- **Subject:** TCW the product, or this repository itself.
- **Read by a program:** whether TCW, the plugin harness or a script reads it.

## How it is recorded: by folder, not by a header in each file

One map, in `docs/development/documentation.md`, gives the four answers for each
folder pattern. A test fails when a tracked Markdown file matches no rule.

A metadata header in every file was rejected:

- Lifecycle prompt files are injected into agent instructions as written, so a
  header would reach the agent unless TCW strips it (not checked).
- TCW writes the taxonomy, capabilities and work store files itself (about 380).
- `scripts/cut_version.py` merges the changelog and release-notes entry files.
- Nothing could check that a per-file header stays true; the map can be checked.

## Steps for deciding where a new file goes

Ask in order and stop at the first "yes":

1. **Does a program read it?** Then that program decides the location: the
   plugin harness (`skills/`, `agents/`), TCW's package (`tcw/**`), TCW through
   this repo's configuration (`.tcw/prompts/`, `.tcw/hooks/`), the stores
   (`docs/taxonomy|capabilities|work`), or `cut_version.py` (`upcoming/`).
2. **Must every agent session in this repo have it?** `AGENTS.md`, kept short,
   since it is loaded on every session. (`CLAUDE.md` is a link to it.)
3. **Is it about how TCW itself is built, released or run as a project?**
   Contributors: `docs/development/`.
4. **Is it about how to use TCW?** Users: first-time essentials in `README.md`;
   how-to and reference in `docs/guide/`; moving between versions in
   `docs/upgrading/`; per-version changes in the release notes.
5. **Does it describe something no longer true?** `docs/development/history/`.

## Tree

```
README.md                  users · person · entry point; stays short, links out
CONTRIBUTING.md            contributors · person · entry point (new; README's "Development" moves here)
AGENTS.md  (CLAUDE.md →)   contributors · agent · loaded automatically
skills/**, agents/**       users · agent · loaded by the plugin harness (location fixed by the plugin format)
tcw/**/prompts, procedures users · agent · loaded by tcw in every project (package data)
tcw/**/cli.py help text    users · both · the source for each command's options
.tcw/prompts/              contributors · agent · loaded by tcw through this repo's configuration
  lifecycle/               abstraction, harness, implementation, review
  lifecycle/templates/     spec, spec-bug
  procedures/              create-work
.tcw/hooks/                contributors · program · commit-item-after-move.sh
docs/
  guide/                   users · person (ai-harness.md included: its reader drives the agent)
  upgrading/               users · person · the migration guides, moved from docs/ root
  release-notes/           users · person · per version, plus upcoming/ (read by cut_version.py)
  changelogs/              users and contributors · person · per version, plus upcoming/
  taxonomy/ capabilities/ work/   contributors · both · this repo's TCW stores (read and written by tcw)
  development/             contributors · both
    documentation.md       these rules and the folder map
    releasing.md, use-cases.md, coding guidelines, runbooks
    history/               plan/phase-*, tcw-3.0-migration-log.md
tests/**/*.md, evals/**/*.md   contributors · next to the code they describe or serve as test data for
examples/**                example projects · users and contributors · person · browsable TCW projects
                           that are also test data for tests/test_examples.py (TCW-191); one rule
                           covers the whole folder, because each example follows its own project's
                           layout (its own .tcw/prompts/, .tcw/hooks/, work documents), not this repo's
```

## Work that lands before this (TCW-190 to TCW-193)

Agreed with the session planning TCW-190 on 2026-12-10; this item is done after
that work is merged, on `main`.

- **No change to the configuration format.** TCW-191 adds only `examples/**`
  and `tests/test_examples.py`, and leaves the files TCW-195 moves unchanged,
  except one new `work.documentation` entry in `.tcw/tcw-config.yaml`
  (`examples/<setup>/README.md`, trigger `Public-API`; TCW-191 Design 6,
  commit b618b26e). TCW-195 edits the same list afterwards. Each example
  project sits in `examples/<setup>/<project-id>/`.
- **`examples/` gets one rule, "example projects"** (above), so the coverage
  test passes over the examples' READMEs and work documents.
- **The examples already use `.tcw/prompts/` and `.tcw/hooks/`**, the folders
  TCW-196 recommends. If those names ever change, tell the TCW-190 work so the
  examples follow.
- **TCW-192 edits the sample commands and output in `README.md` and
  `docs/guide/*.md`**, not their structure. TCW-195 (moving README's
  "Development" section) and TCW-197 (removing copies from the guides) start
  from those edited files.
- **Sample output gets an owner too:** once TCW-192 and TCW-193 land, the
  example projects own every sample of `tcw` output shown in the README and
  guides, and TCW-193's test keeps them matching. TCW-197 must not reintroduce
  hand-written output.
- **The hook script:** the user told the TCW-190 session to leave
  `commit-item-after-move.sh` alone for now, and told this one to move it to
  `.tcw/hooks/` in TCW-195. Both hold, since TCW-195 comes after; confirm with
  the user before moving it.

## Decisions and the reasons for them

- **`docs/development/`, not `docs/meta/`.** Without the stores and changelogs it
  holds contributor material, which "development" names plainly.
- **The stores stay at `docs/taxonomy|capabilities|work`.** That is TCW's default
  location for every project (`tcw/store/fs.py`, `tcw/validate.py`, migrate),
  and this repo is the reference project that shows the defaults working.
  Moving `docs/work` would also rename more than 200 files and break paths
  quoted in Jira comments and old commits. The map labels them instead.
- **Release notes are for users.** Their main section is "Upgrading". Changelogs
  are mixed (they have an "Internal" section). Both stay at `docs/` level, which
  also keeps the paths `cut_version.py` reads.
- **Migration guides are user instructions with an expiry date:** `docs/upgrading/`.
  The 3.0 migration log records how this repo was migrated: history.
- **The rule files used as prompts move even though people read them too.**
  "Anything TCW feeds to an agent lives in `.tcw/prompts/`" is simpler than a
  rule with exceptions. README's links to `abstraction.md` must follow, since
  folders starting with a dot are easy to miss when browsing.
- **The hook script moves to `.tcw/hooks/`.** It is a program TCW runs, not a
  prompt, and in its new place it shows users the layout TCW recommends.
- **TCW users are encouraged to do the same (TCW-196).** `.tcw/.gitignore`
  excludes only the two personal files, so `.tcw/prompts/` and `.tcw/hooks/`
  are committed by default, and `file:` paths resolve from the project root.
  (Corrected 2026-12-10: stage and procedure bindings do not cross a parent
  link at all; only `work.tags` and `work.jira` do, `tcw/config.py:69`. So in a
  monorepo each project keeps its own `.tcw/prompts/`, and shared text is
  copied or produced by a `generate:` script; TCW-196's spec, Design 4.) It is advice,
  not a requirement, and `tcw project new` does not create the empty folders.

## One owner per fact (TCW-197)

- A command's options: its `--help`. `docs/guide/cli.md` already covers only
  the rules shared by every command, and a test checks its exit-code table.
- Concepts, configuration keys and behavior: `docs/guide/`.
- Skills: only what an agent needs and a person does not (when to act, what to
  decide, in what order), linking to the guide or `--help` for facts.
- README: the pitch, installation and links; the reason the guides were split
  out of it still holds.
- Sample `tcw` output in the README and guides: the example projects under
  `examples/`, kept matching by TCW-193's test.

Checked on 2026-12-10: the installed Claude Code and Codex plugin copies include
`docs/guide/`, and Pi installs from a full git clone, so skills can link to the
guides.
