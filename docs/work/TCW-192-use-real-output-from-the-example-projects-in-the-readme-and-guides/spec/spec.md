# Spec — Use real output from the example projects in the README and guides

## Capability changes

None. TCW itself (the CLI, the plugin and the skills) does not change, as
the request's **Product changes** section says. The change is to
documentation and to one documentation test. `capabilities.yaml` declares no
changes.

## Problem

The README and the guides show `tcw` commands and output written by hand,
about projects that do not exist (`core`, `app`, `top`, `mobile`, `demo`,
`workspace`, `billing/invoices`, `auth/login`). Nothing ties them to what
`tcw` prints, so they drift, and a reader cannot run them.

Examples, checked against the current output:

- `docs/guide/cli.md:173-182` shows `tcw capabilities show billing/refund
  --scope down` with an `overridden by:` line and two status groups. The
  same command, run in the `complex` example after a child sets its own
  status (`tcw -C ../shop-mobile capabilities set checkout/pay --status
  Partial --field "Gaps=..."`, then `tcw capabilities show checkout/pay
  --scope down` in `shop`), prints the same lines and also an `overrides:`
  line and a `body:` section that the sample leaves out.
- `docs/guide/multi-repo.md:142-150` shows `tcw project info` as seven
  lines. Run in `examples/complex/shop-web`, it prints seventeen: the kinds
  of line the sample shows, then `settings:`, `stores:`, `overrides:` and
  the count of paths shared by unrelated projects, none of which the sample
  mentions.
- `docs/guide/configuration.md:297-299` and `docs/guide/multi-repo.md:302-304`
  show a message ending `fetch it with 'tcw project provision lib'`. For a
  parent with no manifest entry, which is what a child copied on its own
  has, the message ends `add it to .tcw/tcw-manifest.yaml or
  .tcw/tcw-manifest.local.yaml` (checked by copying `recipes-mobile` without
  `recipes` and running `tcw work tags list`, exit code 7).

TCW-191 has now checked in eight working projects under `examples/`, in
three setups (`unary`, `simple-inheritance`, `complex`), with tests that run
`tcw` against them (`tests/test_examples.py`). The output can now come from
them.

Nothing marks which documented samples are real today, so TCW-193, which is
to re-run them, has nothing to find. Its request says its cost is "unknown
until TCW-192 settles how samples are marked in the docs".

One test reads every `tcw` command written in the documentation:
`tests/test_documented_cli_surface.py:115-129` (`_invocations`) checks that
each verb and flag exists. In a fenced block it reads only lines that start
with `tcw ` (`:125`). A command written after a `$ ` prompt, as real
terminal sessions are written, is not read. Today that is one line,
`docs/guide/cli.md:406`. A conversion that writes every command after `$ `
would take every converted command out of that check.

## Goals

1. Every sample listed as **convert** in Design 2 is replaced by commands a
   reader can run in a named example project, followed by exactly what
   `tcw` printed when they were run.
2. Each such sample is marked in a way a program can find, naming the
   example project it ran in (Design 1), so TCW-193 can re-run it.
3. Every sample listed as **stays** in Design 2 is left as it is, and the
   spec records why.
4. Commands written after `$ ` are still checked by
   `tests/test_documented_cli_surface.py`.
5. Nothing private reaches the public repository: no folder of the machine
   the output was captured on, and no real person's name.

## Non-goals

- A test that re-runs the documented commands and compares their output
  (TCW-193).
- Wording, link and heading fixes in the guides (TCW-41), beyond the
  sentences that introduce a converted sample and name its projects, which
  must change with it (Design 3).
- Removing copies of facts between guides and skills (TCW-197).
- Moving any file (TCW-195), including
  `docs/guide/examples/commit-item-after-move.sh`.
- Samples outside `README.md` and `docs/guide/`: the skills
  (`skills/**`), the capability records (`docs/capabilities/**`), and the
  archival documents (`docs/work/`, `docs/plan/`, `docs/changelogs/`,
  `docs/release-notes/`, the `docs/migration-guide-*.md` files and
  `docs/tcw-3.0-migration-log.md`), which record what was true when they
  were written. `docs/use-cases.md`, `docs/lifecycle/**`,
  `docs/procedures/create-work.md` and `docs/releasing.md` were surveyed and
  hold no `tcw` command or output sample (only folder trees, a template and
  `scripts/cut_version.py`).
- Blocks that are not command samples: configuration file contents (YAML),
  item and record file contents (Markdown with front matter), folder trees,
  `tcw://` address syntax, hook scripts, installation commands and the
  harness slash commands in `docs/guide/ai-harness.md`.
- Inline code spans in prose that name made-up projects or items outside
  the sentences that introduce a converted sample.
- Changing anything under `examples/`. Where a sample needs a state no
  example holds, the sample's own commands make it, in a copy (Design 1,
  rule 3). A sample that cannot be made that way stays (Design 2).
- Committing the program used to capture the output. Output is captured
  once; TCW-193 builds the program that re-runs samples.

## Design

### 1. The sample convention

A converted sample is written like this (shown here indented, so that this
spec is not itself a sample):

    <!-- tcw-example: complex/shop -->
    ```console
    $ tcw -C ../shop-mobile capabilities set checkout/pay --status Partial --field "Gaps=Gift cards are not taken yet"
    wrote docs/capabilities/checkout/pay/tcw-capability.yaml
    $ tcw capabilities show checkout/pay --scope down
    full-id: shop.capabilities/checkout/pay
    ...
    ```

The rules:

1. **The marker.** An HTML comment, `<!-- tcw-example: <folder> -->`, on the
   line directly before the opening fence, with the same indentation. GitHub
   does not display HTML comments. `<folder>` is the project folder relative
   to `examples/`: one of `unary/bookshelf`, `simple-inheritance/recipes`,
   `simple-inheritance/recipes-mobile`, `complex/company`,
   `complex/libraries/payments`, `complex/shop`, `complex/shop-web`,
   `complex/shop-mobile`. The marker names no documentation path, so it
   survives TCW-195 moving documents.
2. **The block.** The fence's language is `console`. A line starting `$ ` is
   a command; every other line is what the commands before it printed. Each
   command is one line. Standard output and standard error are shown
   together, in the order a terminal shows them (so capture runs Python
   unbuffered, `PYTHONUNBUFFERED=1`; piped output is otherwise held back
   and printed after the messages on standard error).
3. **Where it runs.** The commands run in order, under `sh`, starting in the
   named project folder of a **fresh copy of its setup**: the files git
   lists under `examples/<setup>/`, as `copy_setup` in
   `tests/test_examples.py:48` copies them, placed at
   `<some folder>/examples/<setup>/`. Each sample starts from its own fresh
   copy, so samples do not depend on each other or on their order. A
   sample's commands may change the copy, with `tcw` commands and, only to
   make a project "not on this machine" or "declared twice", with `mkdir`
   and with `mv` or `cp -R` of a whole project folder, as a person rearranging their
   checkouts would. A `cd` line changes the folder for the lines after it.
   No sample edits a file by hand. No command names an item that an
   earlier line of the same sample created, because that item's folder
   name holds the day it was made and a reader on another day would get
   another name; later lines act on checked-in items instead. Text a
   command reads from standard input is given on the same line with
   `printf '...' |`; a command given no such text reads an empty standard
   input.
4. **The environment.** No `TCW_*` variable set except
   `TCW_NO_PERSONAL_CONFIG=1`, so no personal configuration and no real
   name is read; `tcw` installed from the branch being changed.
5. **One substitution.** Where `tcw` prints an absolute path, the folder
   holding the copy's `examples/` folder is written `<clone>`, so a path
   reads `<clone>/examples/complex/shop`. The sentence introducing the first
   such sample in each document says that `<clone>` stands for the folder TCW
   was cloned into. No other change is made to the output: nothing is
   shortened, reordered or reworded. A sample whose output is long is made
   short by choosing a narrower command (for example `--namespace`), never
   by cutting the output.
6. **Unmarked blocks are not real output.** A block with no marker is
   syntax, a template or an invented illustration, and TCW-193 ignores it.

`examples/README.md` gains a short section, "Samples in the guides", that
states rules 1 to 6, so a reader knows where a sample came from and a
contributor knows how to refresh one. TCW-191's rule that example READMEs
show no output (its spec, Non-goals) is unchanged: the samples live in the
README and the guides.

*Alternatives considered.* (a) Keep the language `text`/`sh` and put the
command in the marker: rejected, because a reader would not see the command
that produced the output. (b) A marker naming the setup only, with `cd` as
the first line: rejected, because every sample would then begin with a line
the reader must read past. (c) Store captured output in separate files and
include them: rejected, because Markdown on GitHub cannot include files.

### 2. The samples

Every fenced block in `README.md` and `docs/guide/*.md` that holds a `tcw`
command or `tcw` output, by the line of its opening fence on `main` at
`041f87c9`. Folders are relative to `examples/`. "Copy" means the sample's
commands change its copy (Design 1, rule 3).

A block **stays** for one of these reasons:

- **S1, Jira**: it needs a Jira-mode project or a Jira site; no example has
  one (TCW-190, Out of scope).
- **S2, a hand-written file**: it shows TCW's message about a file a person
  wrote wrongly or inconsistently. No `tcw` command writes such a file, and
  rule 3 forbids editing files by hand.
- **S3, another version**: it needs a TCW 3.x project or a file written by
  a newer TCW.
- **S4, outside the examples**: it needs git remotes, a network, a home
  folder layout, or a project kind no example has.
- **S5, syntax**: it uses only placeholders (`<item>`, `<full id>`) or shell
  variables, or is a script pattern; it shows how to write a command, not a
  run of one, and names no made-up project.
- **S6, a template**: it lists the forms of a message with `<id>` and
  `<reason>` placeholders.
- **S7, a new project**: it creates a project, which an example already is.

| # | Where | What | Decision | Example and commands |
| - | ----- | ---- | -------- | -------------------- |
| R1 | `README.md:260` | `tcw project new` | stays, S7 | |
| R2 | `README.md:305` | add and list taxonomy terms | convert | `unary/bookshelf`, copy: `taxonomy add` a term, `taxonomy add --kind feature --vocab`, `taxonomy list` |
| R3 | `README.md:319` | add, list, set a capability | convert | `unary/bookshelf`, copy: `capabilities add`, `capabilities list --status Missing`, `capabilities set --status` |
| R4 | `README.md:361` | new item, advance, list | convert | `unary/bookshelf`, copy: `work new`, `work advance`, `work list` |
| C1 | `docs/guide/cli.md:173` | `show --scope down` with a child's own status | convert | `complex/shop`, copy: `-C ../shop-mobile capabilities set checkout/pay --status Partial --field "Gaps=..."`, then `capabilities show checkout/pay --scope down` |
| C2 | `docs/guide/cli.md:212` | warning: a child is unavailable in a `--scope down` view | convert | `complex/shop`, copy: `mv ../shop-mobile ../libraries/`, then `work list --scope down` |
| C3 | `docs/guide/cli.md:279` | `capabilities list --scope down --json` | convert | `complex/shop`, copy: as C1, then `capabilities list --scope down --namespace checkout --json` |
| C4 | `docs/guide/cli.md:324` | the same with `--project` | convert | `complex/shop`, copy: as C1, then `--project shop-mobile` |
| C5 | `docs/guide/cli.md:338` | `--json` with a parent missing (`"partial": true`) | convert | `simple-inheritance/recipes-mobile`, copy: `mkdir ../elsewhere`, `mv ../recipes ../elsewhere/` (note (a)), then `capabilities list --json` |
| C6 | `docs/guide/cli.md:386` | text read from standard input | convert | `unary/bookshelf`, copy: `work new` and `work comment` reading standard input |
| C7 | `docs/guide/cli.md:405` | `work new --parent` prints the nested identifier | convert | `unary/bookshelf`, copy: `work new ... --parent 2026-12-10-reserve-a-book` |
| C8 | `docs/guide/cli.md:508` | capture `$ITEM` in a script | stays, S5 | |
| C9 | `docs/guide/cli.md:516` | act on the exit code | stays, S5 | |
| F1 | `docs/guide/configuration.md:53` | a 3.x project refused | stays, S3 | |
| F2 | `docs/guide/configuration.md:164` | no `tcw-version`; a newer file | stays, S2 and S3 | |
| F3 | `docs/guide/configuration.md:247` | `config --origin` merging `work.jira` | stays, S1 | |
| F4 | `docs/guide/configuration.md:297` | exit 7, parent not on this machine | convert | `simple-inheritance/recipes-mobile`, copy: as C5, then `work tags list` |
| F5 | `docs/guide/configuration.md:344` | a parent's broken `work.tags` | stays, S2 | |
| F6 | `docs/guide/configuration.md:493` | `work docs` and `--json` | convert | `unary/bookshelf`: `work docs`, `work docs --json` |
| J1-J7 | `docs/guide/jira.md:156, 201, 283, 305, 361, 379, 391` | Jira credentials, inherited `work.jira`, tickets, verdicts in Jira, a recorded blocker, changing another project's item in a Jira setup | stays, S1 | |
| L1 | `docs/guide/linking-and-validation.md:133` | `validate` and `validate --remote` | stays, S5 (no made-up name; `--remote` is also S1) | |
| L2 | `docs/guide/linking-and-validation.md:330` | a state file that is not a mapping | stays, S2 | |
| M1 | `docs/guide/multi-repo.md:113` | a child that does not name its parent | stays, S2 | |
| M2 | `docs/guide/multi-repo.md:142` | `project info` and the load order | convert | `complex/shop`: `project info` (two parents, `company` then `payments`, so the last listed wins, as the bullets above the sample say) |
| M3 | `docs/guide/multi-repo.md:158` | no load order keeps every project's order | stays, S2 | |
| M4 | `docs/guide/multi-repo.md:212` | an absolute path in a shared manifest | stays, S2 | |
| M5 | `docs/guide/multi-repo.md:257` | a project declared by two folders | convert | `simple-inheritance/recipes-mobile`, copy: `cp -R ../recipes ../recipes-copy`, then `capabilities list` |
| M6 | `docs/guide/multi-repo.md:290` | warning: inherited taxonomy not on this machine | convert | `simple-inheritance/recipes-mobile`, copy: as C5, then `taxonomy list` |
| M7 | `docs/guide/multi-repo.md:302` | exit 7 for `work.tags` | convert | as F4 |
| M8 | `docs/guide/multi-repo.md:324` | three warning forms | stays, S6 | |
| M9 | `docs/guide/multi-repo.md:370` | changing another project's item refused | convert | `complex/shop-web`: `work edit shop.work/2026-12-10-launch-the-new-storefront --priority high` (refused, writes nothing) |
| M10 | `docs/guide/multi-repo.md:381` | `-C` with an address and with a folder | convert | `complex/shop-web`, copy: `-C tcw://shop.path/ work edit ...`, `-C ../shop-mobile work new ... --parent shop.work/...` |
| M11 | `docs/guide/multi-repo.md:431` | `work.path` not relative | stays, S2 | |
| M12 | `docs/guide/multi-repo.md:439` | one store inside another | stays, S2 | |
| M13 | `docs/guide/multi-repo.md:499` | `fetched 1, failed 1` | stays, S4 | |
| M14, M15 | `docs/guide/multi-repo.md:539, 549` | provision refusing a clone's place | stays, S4 | |
| T1 | `docs/guide/taxonomy-and-capabilities.md:31` | taxonomy add, list, show, search, path | convert | `unary/bookshelf`, copy |
| T2 | `docs/guide/taxonomy-and-capabilities.md:83` | labels | convert | `unary/bookshelf`, copy: the `area` label the terms already carry |
| T3 | `docs/guide/taxonomy-and-capabilities.md:179` | capabilities add, list, show, search, drift, set, rm | convert | `unary/bookshelf`, copy |
| T4 | `docs/guide/taxonomy-and-capabilities.md:289` | `project convert-records` | stays, S5 | |
| T5 | `docs/guide/taxonomy-and-capabilities.md:332` | `taxonomy rename`, `capabilities move` | convert | `unary/bookshelf`, copy; see note (b) |
| T6 | `docs/guide/taxonomy-and-capabilities.md:385` | `show` of an override | convert | `simple-inheritance/recipes-mobile`: `capabilities show recipes/add-a-recipe` (the override is checked in) |
| T7 | `docs/guide/taxonomy-and-capabilities.md:409` | `capabilities reset` | convert | `simple-inheritance/recipes-mobile`, copy: `capabilities reset recipes/add-a-recipe` |
| T8 | `docs/guide/taxonomy-and-capabilities.md:437` | an override left overriding nothing | convert | `simple-inheritance/recipes-mobile`, copy: `-C ../recipes capabilities rm recipes/view-a-recipe`, then `validate` |
| T9 | `docs/guide/taxonomy-and-capabilities.md:448` | two parents with one path | convert | `complex/shop`, copy: `capabilities rm checkout/pay`, then `capabilities list --scope up` |
| T10 | `docs/guide/taxonomy-and-capabilities.md:485` | the `--scope down` commands | convert | `complex/shop`, copy: as C1 |
| T11 | `docs/guide/taxonomy-and-capabilities.md:498` | `show --scope down` with statuses | convert | `complex/shop`, copy: as C1 |
| T12 | `docs/guide/taxonomy-and-capabilities.md:579` | a project with no capabilities ledger | stays, S4 | |
| V1-V3 | `docs/guide/web-viewer.md:6, 77, 192` | `serve`, and the commands an item's page names | stays, S5 | |
| W1 | `docs/guide/work.md:164` | a stray file in an item folder | stays, S2 | |
| W2 | `docs/guide/work.md:185` | `work path` forms | stays, S5 | |
| W3 | `docs/guide/work.md:303` | the comment a forced move records | convert | `unary/bookshelf`, copy: `work advance 2026-12-10-reserve-a-book --to completed --force --reason "..."`, then `work show` |
| W4 | `docs/guide/work.md:382` | new, list, show, edit | convert | `unary/bookshelf`, copy |
| W5 | `docs/guide/work.md:449` | `old -> new` lines of a rename | convert | `unary/bookshelf`, copy: `work rename 2026-12-10-reserve-a-book ...` (it has a nested child, so two lines) |
| W6 | `docs/guide/work.md:480` | removing an inherited tag refused | convert | `simple-inheritance/recipes-mobile`: `work tags rm bug` (refused, exit 3, writes nothing) |

**Counts.** 64 blocks: 32 convert and 32 stay. By file, convert/stay:
`README.md` 3/1, `cli.md` 7/2, `configuration.md` 2/4, `jira.md` 0/7,
`linking-and-validation.md` 0/2, `multi-repo.md` 6/9,
`taxonomy-and-capabilities.md` 10/2, `web-viewer.md` 0/3, `work.md` 4/2. By
example: `unary` 13, `simple-inheritance` 9, `complex` 10. The stays by
reason: S1 8, S2 9, S3 1 (F2 is counted under S2), S4 4, S5 8, S6 1, S7 1.

Notes:

- (a) **"Not on this machine."** A parent is missing for a child when no
  folder next to it, nor any folder above it, declares the parent, and no
  manifest lists it (TCW-191 spec, Design 1). In a copy, moving the parent
  into a folder that is neither next to the child nor above it does that:
  for `recipes-mobile`, `mkdir ../elsewhere` then
  `mv ../recipes ../elsewhere/`; for `shop-mobile` as a child of `shop`,
  `mv ../shop-mobile ../libraries/`. Checked by hand on 2026-12-11 in
  copies: the first makes `taxonomy list` in `recipes-mobile` warn and
  `work tags list` exit 7; the second makes `work list --scope down` in
  `shop` warn that `shop-mobile` is unavailable. Moving a project to
  another folder *next to* the child (such as `../shop-mobile-moved`) does
  not hide it: the search still finds it there.
- (b) **Choosing what to rename.** TCW-191's review (round 1, "Needs a
  separate change") found that `tcw taxonomy rename shelf bookcase` prints
  about 20 "not rewritten" lines, because the word is common in the
  descriptions. The plan picks a term and a capability whose rename prints
  little, and shows all of it (rule 5).
- Each "convert" row may adjust the commands of the original block to what
  the example holds, but keeps every verb and flag the original block
  taught. Where the original block had commands without output, the
  converted block shows each command's output.

### 3. The text around a converted sample

A converted sample comes with the sentence or two that introduce it. Those
change so that text and sample agree:

- they name the example project and link its setup's README (for example
  `[the complex example](../../examples/complex/README.md)`);
- every made-up name they use for the sample's projects, records or items
  (`core`, `app`, `billing/refund`, `demo.work/...`) becomes the example's
  name;
- where they state an exit code, it is the code the command exited with.

Nothing else in the surrounding prose changes (TCW-41).

### 4. Commands after `$ ` stay checked

`tests/test_documented_cli_surface.py` changes in `_invocations` (`:115-129`):

1. A fenced line starting `$ tcw ` is a command; the `$ ` is dropped and the
   rest is checked like any other.
2. In a fenced block holding at least one line that starts `$ `, the lines
   that do not are output and are not read as commands. Today an output
   line such as `tcw work tags rm: tag 'billing' is inherited ...` is read
   as a command, and passes only because `rm:` ends the verb walk.

Two new cases in its parametrized `test_only_real_invocations_are_parsed`
(or a new test beside it) pin both rules. `tests/test_docs_describe_3_0.py`
imports `_invocations` (`:31`), so its own command check gains the same
reading.

### 5. A check of the convention itself

A new test module, `tests/test_doc_samples.py`, reads `README.md` and every
`docs/guide/*.md`, and for every `tcw-example` marker checks:

1. the folder it names is under `examples/` and holds `.tcw/tcw-config.yaml`;
2. the next line opens a fence whose language is `console`, at the same
   indentation;
3. the block holds at least one line starting `$ tcw `;
4. the block holds no `/Users/`, `/home/`, `/private/`, `/tmp/`, `/var/` or
   `C:\` (an absolute path must be written with `<clone>`, rule 5).

It also checks that `examples/README.md` has the "Samples in the guides"
section. It runs no `tcw` command: re-running the samples is TCW-193.

### 6. Documentation entries

From `tcw work docs`:

- `README.md` [Public-API]: fires (samples R2 to R4).
- `docs/guide/<topic>.md` [Guide-Topic-Change]: fires (the guides' samples).
- `docs/guide/jira.md` [Jira-Change]: does not fire; every Jira sample stays.
- `examples/<setup>/README.md` [Public-API]: fires for `examples/README.md`
  (the new section); the setup READMEs do not change.
- `docs/release-notes/upcoming/<folder>.md` [Public-API]: fires. The guides
  now point readers at the examples, and their output is real (TCW-191
  plan, step 9, left this entry to this item).
- `docs/changelogs/upcoming/<folder>.md` [Any-Code-Change]: fires (Design 4
  and 5 change and add tests; the guides' samples under `Changed`).
- `skills/<component>/SKILL.md`, `skills/configure/references/<document>.md`,
  `docs/use-cases.md`: do not fire. No component, key or setup changes.

## Abstraction litmus test

No new operation, and no change to an existing one. The change is to
documentation, one documentation test and one new documentation test. Every
sample is produced by the existing CLI, and the examples' work items use the
filesystem backend.

## Use cases

- **UC-1**: `unary/bookshelf` provides the single-project samples (R2 to R4,
  C6, C7, F6, T1 to T3, T5, W3 to W5). Nothing changes for a project.
- **UC-2**: `complex/libraries/payments` is the library `shop` reads; T9
  shows what happens when `shop` stops choosing between its two parents.
- **UC-3**: the `complex` samples (C1 to C4, M2, M9, M10, T9 to T11).
- **UC-4, UC-5, UC-7**: not shown, for the reasons TCW-191 gives (a second
  repository, Jira, a published remote). The samples that need them stay
  (S1, S4).
- **UC-6**: C2, C5, F4, M6 and M7 show a related project that is not on
  this machine, made by moving a project folder in a copy (Design 2,
  note (a)).
- **UC-8**: each sample runs in one setup's copy, and the search cannot
  cross between setups (TCW-191 spec, Design 1).
- **S-3**: filesystem backend only; Jira samples stay.
- **S-4**: samples run in a copy, which is what a reader who copies a setup
  has; in place, reading samples print the same apart from `<clone>`.
- **S-5**: personal configuration is off during capture (Design 1, rule 4).
- **S-9**: samples show the output of the TCW on the branch; a later change
  to output makes them stale until refreshed (Risks).

Checklist (`docs/use-cases.md`, "The checklist"): projects are located by
the sibling search and by manifests, as the examples already are; nothing
writes to another project (M9 shows the refusal); parent links of several
levels, two parents and a missing parent appear in samples; filesystem only;
unattended runs, harnesses, file formats and keys are not touched; capture
runs in copies, so nothing in the repository stops halfway; no cost to UC-1.

## Acceptance criteria

1. Every block in Design 2 marked **convert** carries a `tcw-example` marker
   (Design 1, rule 1) naming the folder its row gives, and its fence's
   language is `console`. Its commands keep every verb and flag of the block
   it replaced.
2. Every block marked **stays** is byte for byte as it was at `041f87c9`,
   apart from any change TCW-41, TCW-196 or TCW-200 made before this item
   merges.
3. For every marked block, running its `$ ` lines as Design 1 rules 3 and 4
   say, from a fresh copy of its setup, prints exactly the block's other
   lines once the folder holding the copy's `examples/` is written `<clone>`,
   except that a date or time the command wrote at the moment it ran (an
   item folder's date, a comment's timestamp) may differ from the day of
   the check. The reviewer checks this by re-running at least ten marked
   blocks, chosen to include at least one from each of the three setups,
   one that moves a project folder, one with `--json`, and one that is
   refused with a non-zero exit code.
4. No line of any marked block was shortened: no `…` or `...` stands for
   omitted output.
5. The sentences introducing each converted block name its example project
   and link the setup's README, and name no made-up project, record or item
   of the old sample (Design 3).
6. `examples/README.md` has a section "Samples in the guides" stating rules
   1 to 6 of Design 1, including what `<clone>` means.
7. `tests/test_documented_cli_surface.py` reads `$ tcw ...` lines as
   commands and skips the output lines of a block that holds `$ ` lines; a
   test pins each rule; and a deliberately wrong flag written after `$ ` in
   a guide makes `test_documented_verbs_and_flags_exist` fail (checked by
   hand, then undone).
8. `tests/test_doc_samples.py` exists with the four checks of Design 5,
   run over the real documents, and holds one test per check that feeds the
   checker a short made-up text breaking that rule (a marker naming a
   missing folder, a `text` fence after a marker, a block with no `$ tcw`
   line, a block holding `/Users/`) and asserts the checker reports it.
9. `git diff main...` holds no `/Users/`, `/home/`, `/private/` or `/tmp/`
   path and no real person's name (checked with `git grep` over the changed
   files and with the reviewer reading the diff).
10. Nothing under `examples/` changes except `examples/README.md`, and no
    file outside `README.md`, `docs/guide/*.md`, `examples/README.md`,
    `tests/test_documented_cli_surface.py`, `tests/test_doc_samples.py` and
    the two upcoming entry files changes, apart from a row added to
    TCW-195's folder map (`docs/development/documentation.md`) if TCW-195
    landed first and this item added a Markdown file no row covers, and
    apart from conflict resolutions made while rebasing (Risks).
11. Bare `pytest` passes, including `tests/test_examples.py`,
    `tests/test_documented_cli_surface.py`, `tests/test_docs_describe_3_0.py`,
    `tests/test_docs_describe_4_0.py` and `tests/test_possessive_wording.py`.
12. `docs/release-notes/upcoming/<folder>.md` and
    `docs/changelogs/upcoming/<folder>.md` exist, named by this item's
    folder name, and `tests/test_upcoming_entries.py` passes.

### Coverage

The axes are the six rules of Design 1, and Design 3 to 5. A cell names the
criterion that checks it, or `n/a` with the reason.

| Design part | Criteria |
| --- | --- |
| 1, rule 1 (marker) | 1, 8 (check 1) |
| 1, rule 2 (`console`, `$ ` lines) | 1, 3, 8 (checks 2 and 3) |
| 1, rule 3 (fresh copy, folder moves only) | 3 |
| 1, rule 4 (environment) | 3, 9 |
| 1, rule 5 (`<clone>`, nothing cut) | 3, 4, 8 (check 4), 9 |
| 1, rule 6 (unmarked blocks) | 2 |
| 1, `examples/README.md` section | 6, 8 |
| 2, convert rows | 1, 3 |
| 2, stays rows | 2 |
| 3, introducing text | 5 |
| 4, `$ ` parsing | 7, 11 |
| 5, convention check | 8, 11 |
| 6, documentation entries | 12; the setup READMEs and `jira.md` are unchanged by 10 |

## Risks

- **Output goes stale.** Any later change to a command's output (TCW-50, at
  plan, changes list output) leaves marked samples wrong until refreshed.
  TCW-193 adds the check; until then, the marker at least makes every real
  sample findable with `git grep 'tcw-example:'`.
- **Dates.** Samples that create items or comments show the capture date.
  They are real on that day, and TCW-193 must treat such dates as varying.
- **Longer documents.** Real output is longer than the hand-written samples
  (`project info` in `shop`, for M2, prints 20 lines where the sample shows 7). Rule 5 keeps it whole; the plan chooses
  narrow commands.
- **Conflicts with other items editing the same files.** TCW-197 (at plan)
  removes copies between guides and skills, and TCW-41 (at request) fixes
  wording in the same guides; whichever lands second rebases. TCW-195 is
  now implemented in parallel on branch `impl-195` (decided by the lead,
  2026-12-11; it no longer waits for this item). It moves files
  (`docs/lifecycle/*`, `docs/use-cases.md`, `docs/releasing.md`, the
  upgrade guides, the hook script), restructures `README.md` (moving its
  contributor section to `CONTRIBUTING.md`), and adds a folder map in
  `docs/development/documentation.md` with a test that every tracked
  Markdown file matches exactly one row. It leaves sample blocks' content
  alone. Whichever of the two merges second rebases onto the other and
  resolves the conflicts. This item adds no Markdown file of its own
  except the two upcoming entries, which fall under the map's
  `docs/release-notes/**` and `docs/changelogs/**` rows; any other new
  Markdown file it gains must get a row in that map if TCW-195 has landed
  first. Links this item writes from the guides to `examples/` are not
  affected by TCW-195's moves.
- **A reader runs a writing sample in their clone.** Converted samples that
  change files say so in their introducing sentence, as the example READMEs
  already do, and `examples/README.md` says to copy the setup first.
- **A leak of the capturing machine's folders.** Criterion 9 and Design 5,
  check 4, guard it.

## Notes

- Found while surveying: in `complex/shop`, `tcw capabilities list --scope
  down --json` lists `shop-web.capabilities/accounts/sign-in` with one
  status entry for `shop-web` marked `"inherited": true`, although its
  `full-id` is `shop-web`'s own. The override sets no status of its own, so
  this may be intended. Not part of this item; worth a look by whoever owns
  `--scope down`.
- Found while surveying: with its parent missing, `recipes-mobile`'s
  `capabilities list --json` names the override `recipes/add-a-recipe`
  "Add A Recipe", a name made from its path, and marks its own capability
  `mobile/cook-offline` `"partial": true`. Both are what C5 will show; the
  guide's prose around C5 says what `partial` means and is checked against
  the real output at implement.
