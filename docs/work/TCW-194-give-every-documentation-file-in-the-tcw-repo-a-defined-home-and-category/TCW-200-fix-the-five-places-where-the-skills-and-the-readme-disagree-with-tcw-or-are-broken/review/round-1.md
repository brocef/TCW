---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate, read-only reviewer agent (the `tcw:reviewer` agent),
which did not write the code. This round records its findings; the lead
session wrote the file. Reviewed: branch `impl-200` at `2948b313` (6 commits
on merge base `9e3b2f02`), in the worktree `.claude/worktrees/impl-200`.

## Checks run for this round

- Full suite as CI runs it: bare `pytest -q` from the worktree root with the
  worktree's `.venv/bin` first on the search path for programs (`import tcw`
  resolved to the worktree). `9096 passed, 115 skipped in 1140.36s`, exit 0.
- `.venv/bin/tcw validate` from the worktree: `0 errors, 0 warnings, 0 unresolved`.
- Split-table check over `skills/`, `docs/guide/` and `README.md`: reports
  only `skills/configure/references/work.md:241`, the "Binding kinds" table,
  which TCW-196 repairs (see AC-4).
- Documentation entries: checked by hand against every entry `tcw work docs`
  prints (the reviewer could not invoke the `documentation-sync` skill).
  Skill-Driven-Component, Configuration-Key-Change (`work.jira.inbox-query`)
  and README Public-API fire, and the change itself answers each. The
  release-notes and changelog entry files exist, named by the item's folder.
  Jira-Change, Guide-Topic-Change, the `examples/` READMEs and `use-cases.md`
  do not fire: no behavior or guide changed. Nothing missing.

## Acceptance criteria

- **AC-1 (D1): met.** The `work.jira.inbox-query` entry now says the query's
  tickets are added, and that any ticket is listed only if it is in this Jira
  project, at the status of the inbox or the request stage, has no TCW Item,
  is not marked as another TCW project's, and has no folder already named for
  its key. Read against `inbox()` in `tcw/work/jira/tickets.py` (`:75`, `:77`,
  `:79-80`, `:85`) and the `OR` join in `jql.inbox_query`: every condition
  matches, none missing or extra. The comment on TCW-95 is posted
  (2026-12-11T15:39:17Z).
- **AC-2 (D2): met, all four copies** (the user included the setup copy).
  `configure/SKILL.md:50-54`, `configure/references/projects.md:200-203`,
  `work/SKILL.md:153-157` and `setup/references/project.md:133-136` each hold
  one sentence (placement is limited; on a refusal, report it, do not retry,
  offer the ways past it) and a link to
  `multi-repo.md#where-a-clone-may-be-placed`, with no cases listed. The
  remaining grep hits in those files describe the local manifest's purpose,
  not placement. `link_problems` returns no problems for the four files and
  `README.md`; a deliberately misspelled anchor is caught.
- **AC-3 (D3): met.** `README.md:104-107` says the Node.js packages only
  rebuild the web app and TCW, `tcw serve` included, needs no Node.js;
  agrees with `README.md:120-121` and `install.md:77-80`.
  `test_the_web_app_and_the_cli_requirements_do_not_need_node` passes.
- **AC-4 (D4): met for this item's part.** The hook-variable table
  (`work.md:305-314`) is one table of 8 rows; the following paragraph is
  unchanged. The "Binding kinds" table is TCW-196's repair, by plan; the
  check prints nothing only once TCW-196 is on `main`, which plan step 11.1
  checks before this branch merges.
- **AC-5 (D5): met.** `work/SKILL.md:118`, `commands.md:20`, `commands.md:54-55`
  and `commands.md:122` all name the date or the ticket key, matching
  `docs/guide/work.md:30-32` and `:436-437`.
- **AC-6: met.** A repeated sweep finds no other skill, guide or README text
  stating D1–D5 differently.
- **AC-7: not checkable, waived by the user** on 2026-12-11 (the evals were
  skipped). It does not block acceptance.
- **AC-8: met.** Every removed line of `git diff main...impl-200 -- skills`
  is in round 1's 18-row list, each quote matches its cited line on
  `9e3b2f02`, and each fact named is at the cited heading in
  `docs/guide/multi-repo.md` ("Where a clone may be placed", `:516-577`;
  exit codes at `:495-500` and `:576`). The setup copy's "(exit 1)" is
  confirmed by `Run.refuse` in `tcw/provision.py:96-98`.
- **AC-9: met.** Only `README.md`, 7 skill files and 2 new entry files
  change; no file added to or removed from `skills/` or `docs/guide/`, no
  heading or test changed; the suite is green; the near-copy scan's pair list
  is identical before and after, once line numbers are ignored.

## capabilities.yaml

Declares nothing, which is right: no command, key or behavior changed. The
nearest record, `docs/capabilities/work/adopt-a-jira-ticket/description.md`,
already agrees with the corrected D1 text.

## Findings

Belongs to this change, optional, not blocking:

1. Several new lines run past the files' usual wrap width of about 80
   columns (`skills/work/SKILL.md:118`, `:156`; `commands.md:122`;
   `configure/SKILL.md:53`; `projects.md:203`; `setup/references/project.md:135`).
   Markdown renders them the same.
2. `setup/references/project.md:133` reads "**Where a clone may go** is
   limited."; the bold lead-in is now part of the sentence. Correct and clear.

Needs a separate change: none new. Already tracked: the "Binding kinds"
table (TCW-196), the folder-name mistake in
`documentation-sync/references/release-notes-and-changelogs.md` (TCW-94),
and whether the `inbox-query` code should change (TCW-95).
