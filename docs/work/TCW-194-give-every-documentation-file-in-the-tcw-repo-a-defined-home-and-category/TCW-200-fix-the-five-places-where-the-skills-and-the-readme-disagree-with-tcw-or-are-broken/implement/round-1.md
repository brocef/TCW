# Implement round 1

All changes are on branch `impl-200` (worktree
`.claude/worktrees/impl-200`), started from `main` at `9e3b2f02`, not yet
merged. Line numbers below are those of `main` at `9e3b2f02`.

## What was done, by plan step

0. **Worktree and baselines.** The move to `implement` had already been made
   by the lead session. Worktree made on branch `impl-200`, with its own
   `.venv`; `import tcw` from the worktree's root resolves to the worktree.
   Baseline suite (bare `pytest`, `.venv/bin` first on PATH): 9094 passed,
   115 skipped. Near-copy scan and split-table check saved; the split-table
   check printed `skills/configure/references/work.md:241` and `:319`.
1. **Evals: not run.** The user skipped the paid evals on 2026-12-11; AC-7
   is waived (spec and plan, "Decided by the user").
2. **D5** (`36fa0200`): the four folder-name sentences in
   `skills/work/references/commands.md` (`:20`, `:54`, `:121-122`) and
   `skills/work/SKILL.md:118` now say the date or the ticket key. The rename
   row was kept at its table's column width by taking the added words out of
   its trailing padding.
3. **D4** (`d10747de`): the `TCW_FORCED` and `TCW_REASON` rows of the hook
   variables table in `skills/configure/references/work.md` now follow the
   `TCW_CONFIG_DIR` row, padded to the table's widths; the `TCW_SLUG`
   paragraph follows the table word for word. git shows this as the two rows
   moving above the unchanged paragraph. The "Binding kinds" table was not
   touched (left to TCW-196).
4. **D1** (`32907864`): TCW-95 is still at `request`, so the sentence was
   corrected here. `skills/configure/references/jira.md`,
   `work.jira.inbox-query`, now says the query's tickets are added, and that
   with or without it a ticket is listed only if adopting it would be
   accepted: in this Jira project, at the inbox or request stage's status,
   with no TCW Item, not marked as another TCW project's, and with no folder
   already named for its key. Each condition was checked against `inbox()`
   in `tcw/work/jira/tickets.py:75-85`. The comment on TCW-95 is drafted
   below and was not posted by this session; the lead session posts it.
5. **D2** (`9ed48caf`): all four copies, the setup skill's included per the
   user's decision, are cut to one sentence (provisioning's placement is
   limited; on a refusal, report it, do not retry, and offer the user the
   ways past it) and a link to
   `docs/guide/multi-repo.md#where-a-clone-may-be-placed`, with the right
   relative path in each file. `skills/work/SKILL.md`'s plain-text mention
   of the guide became a link. The setup copy keeps "(exit 1)", which the
   guide's section does not state on its own.
6. **D3** (`963bf862`): `README.md`'s Pi paragraph now says the Node.js
   packages a git install brings in only rebuild the web app from its
   sources, and that TCW, `tcw serve` included, does not need Node.js, with
   a link to the CLI section.
7. **Near-copy scan:** run again and compared with the baseline after
   replacing line numbers: identical, so no new close copy.
9. **Documentation entries** (`2948b313`): see below.
10. Full suite, checks and this round.

## Test result, from runs just now

- Bare `pytest` from the worktree's root, `.venv/bin` first on PATH, on the
  final branch: **9096 passed, 115 skipped**, exit 0.
- `.venv/bin/tcw validate` from the worktree: `0 errors, 0 warnings,
  0 unresolved`.
- Split-table check: prints only `skills/configure/references/work.md:241`,
  the "Binding kinds" `generate` row that TCW-196 repairs (step 11.1 checks
  it at merge).
- `link_problems` reports `[]` for all four D2 files and for `README.md`; a
  misspelled anchor was confirmed to be reported, so the check is real.
- AC-2 grep (`hidden\|home folder\|tcw-manifest.local.yaml\|directly inside`)
  over the D2 files: the remaining hits are `projects.md:128`, `:171`, `:189`
  and `setup/references/project.md:48`, `:110`, `:140`, which describe what
  the local manifest is for, not where a clone may go.
- AC-5 grep: the three remaining hits all name the ticket key.
- Sweep repeated: `inbox-query` is described only in `jira.md` (corrected),
  `personal.md` (table row, no claim) and `docs/guide/jira.md` (already
  right). No other copy of the placement rules remains; `commands.md:29`
  points to the work skill's exit 5 rule, which now carries the link.
- AC-9: `git diff --stat main...impl-200` lists `README.md`, the seven skill
  files and the two entry files only; no heading changes; no test file
  changes.

## Removed-sentence list (AC-8)

Covers every removed line of `git diff main...impl-200 -- skills`.

| # | File and line (main) | Removed or replaced text | Where the fact now lives, or why it is gone |
| - | -------------------- | ------------------------ | ------------------------------------------- |
| 1 | `skills/work/references/commands.md:20` (rename row) | "the words after the date" | Corrected to "the date or ticket key"; now true in Jira mode as well. |
| 2 | `skills/work/references/commands.md:54` | "The folder is `<date>-<words>`," | Corrected to "its date (filesystem) or its ticket key (Jira), then the words of its title"; now true in Jira mode as well. |
| 3 | `skills/work/references/commands.md:121-122` | "changes the words after the date, keeping the date." | Corrected to "the date or ticket key, keeping it"; now true in Jira mode as well. |
| 4 | `skills/work/SKILL.md:118` | "changes the words after the date" | Corrected to "the date or ticket key"; now true in Jira mode as well. |
| 5 | `skills/configure/references/jira.md:87-88` | "With `inbox-query`, it offers those and the tickets the query matches." | Corrected; the list never held tickets adopting would refuse. The new text names the filters of `inbox()`. |
| 6 | `skills/configure/references/work.md:319-320` | the `TCW_FORCED` and `TCW_REASON` rows | Not removed: moved into the table and padded. No sentence removed. |
| 7 | `skills/configure/SKILL.md:50-53` | "…but a manifest other than the active project's own two may place a clone only in a non-hidden folder directly inside the folder holding its owner's repository, never in or above the home folder" | "Where a clone may be placed": bullets "The active project's own two manifests are trusted", "Any other manifest may place a clone only in a folder directly inside the folder holding its owner's repository" (which also covers hidden folders), and "Never when that folder is the home folder or a folder above it, or a hidden folder below the home folder". |
| 8 | `skills/configure/SKILL.md:53-55` | "`tcw -C <folder> project provision <id>`, or an entry in that project's `.tcw/tcw-manifest.local.yaml`, is the way out, and the guide [Related projects] in the TCW repository has the rest." | "Where a clone may be placed", "The way out", both bullets. The guide pointer is now the link in the new sentence. |
| 9 | `skills/configure/references/projects.md:199-203` | "A manifest other than the active project's own two may place a clone only in a folder directly inside the folder holding its owner's repository, never in a hidden folder and never in or above the home folder;" | Same three bullets as row 7. |
| 10 | `skills/configure/references/projects.md:203-205` | "`tcw -C <folder> project provision <id>`, run in the owner's folder, or an entry with a `repository` in that project's own `.tcw/tcw-manifest.local.yaml`, is the way out." | "The way out", both bullets, including "The entry needs a `repository` as well as a `path`". |
| 11 | `skills/configure/references/projects.md:205-207` | "The guide [Related projects] has the cases this sentence leaves out and the exit codes." | The cases: "Where a clone may be placed" (now the link). The exit codes: "Fetching what is missing: `tcw project provision`" (a partly failed run exits 1) and "The way out" (exit 5 for a path-only entry), in the same guide. |
| 12 | `skills/work/SKILL.md:151` | "Where the fetched copy may go is limited." | Kept, as the start of the new sentence (now ending in a colon). |
| 13 | `skills/work/SKILL.md:152-158` | "This project's own two manifests (…) may place it anywhere. Any other manifest may place it only in a folder directly inside the folder that holds the repository of that manifest's owner (the project whose `.tcw/` holds the manifest), and not in a folder whose name starts with `.`. Even that is refused when the folder holding the owner's repository is the home folder, a folder above it, or a hidden folder below it." | Same three bullets as row 7; the guide's second bullet also defines the owner. |
| 14 | `skills/work/SKILL.md:158-162` | "There are two ways past a refusal: run `tcw -C <folder> project provision <id>`, …; or add an entry for the project, with a `repository` as well as a `path`, to this project's own manifests or to the owner's `.tcw/tcw-manifest.local.yaml`." | "The way out", both bullets, including "The entry needs a `repository` as well as a `path`". |
| 15 | `skills/work/SKILL.md:162-165` | "The guide on related projects, `docs/guide/multi-repo.md` in the TCW repository, gives the cases this leaves out." | Now the link in the new sentence, keeping "in the TCW repository". |
| 16 | `skills/setup/references/project.md:133-138` | "**Where a clone may go.** The active project's own two manifests may place a clone anywhere. Any other manifest, such as one in a parent's repository, may place a clone only in a folder directly inside … and never when that folder is the home folder, a folder above it, or a hidden folder below it." | Same three bullets as row 7. The bold lead-in is kept. |
| 17 | `skills/setup/references/project.md:138-143` | "Anything else is refused (exit 1), and the refusal names the two ways out: run the command as the manifest's owner, …; or add an entry …, with both its `path` and its `repository`, to the owner's `.tcw/tcw-manifest.local.yaml`, and run the same command." | "(exit 1)" kept in the new sentence. The ways out: "The way out", both bullets. This copy was also incomplete: it named only the owner's local manifest, where the guide also allows the active project's own manifests. |
| 18 | `skills/setup/references/project.md:143-146` | "The cases these rules leave out are in the guide on related projects, `docs/guide/multi-repo.md` in the TCW repository, under "Where a clone may be placed"." | Now the link in the new sentence. |

## What the plan or spec got wrong

- The spec's Non-goals and UC lines still describe the setup skill's copy as
  left alone; the "Decided by the user" block at the top overrides them, and
  the fourth copy was cut. The setup copy turned out to be a fifth
  disagreement as well (row 17): it gave only one of the two places the way
  out may add an entry.
- Plan step 5's wording for `skills/work/SKILL.md` ("keep its text up to …
  Replace 'Where the fetched copy may go is limited.' through …") would have
  dropped that opening sentence; it was kept as the start of the new
  sentence instead, which reads better and loses nothing.
- Plan step 0's baseline suite ran while later steps were already editing
  the worktree (it takes about 20 minutes), so it is a baseline of a mixed
  tree; it passed, and the final run on the finished branch is the one
  that counts.
- Otherwise nothing: the line numbers and quoted text of every step matched
  `main`.

## Records changed

None. `capabilities.yaml` declares nothing, and no taxonomy or capability
record changes: only text describing existing behavior was corrected.

## Documentation entries

- `skills/<component>/SKILL.md` (Skill-Driven-Component): fired; the change
  itself.
- `skills/configure/references/<document>.md` (Configuration-Key-Change):
  fired for `work.jira.inbox-query`; step 4 is the update.
- `README.md` (Public-API): fired; step 6 is the update.
- `docs/release-notes/upcoming/TCW-200-fix-the-five-places-where-the-skills-and-the-readme-disagree-with-tcw-or-are-broken.md`
  (Public-API): written, under `## Fixes`.
- `docs/changelogs/upcoming/TCW-200-fix-the-five-places-where-the-skills-and-the-readme-disagree-with-tcw-or-are-broken.md`
  (Any-Code-Change): written, under `## Fixed`.
- `docs/guide/jira.md`, `docs/guide/<topic>.md`, `examples/<setup>/README.md`,
  `docs/use-cases.md`: do not fire; no behavior, command or guide changes,
  and the guides were already right.

## The comment for TCW-95 (drafted, not posted)

> TCW-200 corrected `skills/configure/references/jira.md`
> (`work.jira.inbox-query`) to say what `inbox()` in
> `tcw/work/jira/tickets.py` does today: the query adds its tickets to the
> list, and every ticket, from the default query or this one, is listed only
> if adopting it would be accepted (this Jira project, the inbox or request
> stage's status, no TCW Item, not another TCW project's, no folder already
> named for the key). What is left here is whether the code should change.

## Rejections answered

None; this is the first round.

## Still open

- AC-7 is waived by the user (evals skipped).
- At merge (plan step 11.1): `main` must hold TCW-196's repair of the
  "Binding kinds" table, or the lead decides whether to wait or repair it
  here.
