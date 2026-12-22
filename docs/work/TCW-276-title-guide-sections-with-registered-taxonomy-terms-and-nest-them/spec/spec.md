# Spec — Title guide sections with registered taxonomy terms, and nest them

## Capability changes

No user gains or loses an ability. `capabilities.yaml` declares the changes:

- **New terms (20):** those approved by the user, listed in
  [`combined.md`](../resources/audit/combined.md).
- **Renamed terms (4):** `record-layout` to `metadata-layout`,
  `project-registry` to `related-projects`, `provisioned-component-stores` to
  `provisioning`, and `store/home-repository` to `home-repository`. A rename is
  declared as one new and one removed.
- **Renamed capabilities (6):** the two "federate" ones, which already say
  "inherit" in their text; the two whose names contain "record"; the
  "documentation gate" one, since nothing is refused there; and the one that
  says "child project" for any other project.
- **Corrected descriptions and links:** the reasons are in the audit of the
  guide each one came from.
- **Reworded only (35):** entries that call an object a "record", or use
  another retired word.

## Problem

- **Titles are sentences, and contents lists are flat.** `docs/guide/cli.md`
  has 13 top-level sections and `docs/guide/jira.md` has 15.
- **Registered terms go unused.** "The load order" (`docs/guide/multi-repo.md`)
  has the term `load-order`; "How hooks run" (`docs/guide/configuration.md`)
  has `work-item/lifecycle-hook`.
- **Ideas TCW depends on have no term:** composing an agent's instructions,
  procedures, bindings, inheritance, gates, findings, and "object", which
  `object-folder` and `override` use without a definition.
- **Two words for one thing.** Taxonomy entries, capabilities and work items
  are "records" in some places and "objects" in others. "Record" also reads as
  a verb, and `docs/guide/cli.md` uses it for a row of JSON.
- **Some text is wrong.** `docs/taxonomy/work-item/handoff/description.md` says
  a handoff is deleted after it is read, while `skills/work/SKILL.md:89` says it
  never is. `docs/guide/configuration.md:563` says a script over the output
  limit "contributes nothing", while the whole prompt fails
  (`tcw/work/resolve.py:401`). The rest are listed in `combined.md`.

## Goals

1. Every guide follows the title rule and is nested by subject.
2. The guides, the taxonomy and the capabilities use one name for each idea,
   and "object" is the one word for all three kinds TCW keeps.
3. The wrong statements the audits found are corrected.
4. The rule is written down, and a test keeps each contents list in step with
   its guide's headings.

## Non-goals

- **Deleting the 19 terms named after skills:** TCW-277.
- **Names a user types or stores:** the `record-layout` key, the
  `tcw project convert-records` command, the `--namespace` option and the
  `extras-sync-records` skill keep their names. Changing them affects projects
  that already use them.
- **"Record" in the skills, `tcw`'s help and its messages,** apart from the
  gate's name. A search finds the word 595 times under `tcw/` and 113 times
  under `skills/`, many of them the verb or code names. It needs its own item.
- **Renaming a guide's file.** Links from outside would break.
- **New behavior,** beyond the gate's name.

## Design

1. **The title rule.** A section that explains how TCW works has a noun title,
   in Title Case, from a taxonomy term or a capability. Where an idea does not
   deserve a term, a plain noun title is used; a term is never registered only
   to justify a title. A section that tells a reader how to do something has an
   instructional title, in sentence case. A section doing both is split, or
   titled by its main purpose.
2. **Readers.** TCW is not only for engineers. Term and capability
   descriptions are written for anyone who knows the product. The everyday
   titles in the Jira guide are the only exception to rule 1, and only where a
   registered name would mean nothing to someone writing a ticket: "Following
   progress", "A ticket that will not be worked on" and "Feedback on a finished
   request".
3. **Outlines.** Each guide takes the outline in section 3 of its audit, as
   changed by "Settled between the reports" in `combined.md`. A departure found
   necessary while writing is listed in the implement round.
4. **One word.** "Object" means a taxonomy entry, a capability or a work item.
   No second general word is used for the first two together; name them
   ("a term or a capability") where work items are excluded. "Row" is for JSON
   output. The names under Non-goals are quoted as they are, and "record"
   stays where it is the verb.
5. **Dynamic Prompting** is TCW composing an agent's instructions from its own
   text and the project's when they are needed. Claude Code's dynamic context
   injection is one way to deliver them. The Lifecycle Hooks section covers
   `pre` and `post` only, and the term `lifecycle-hook` is narrowed to match.
6. **Moved text** follows "Who owns each kind of fact" in
   `docs/development/documentation.md`. Text is cut only where the document
   that owns the fact already states it; otherwise it moves there first.
7. **Links.** Every link in the repository to a changed heading is updated,
   except under `docs/work/`, which is history. The one exception is what
   TCW's own rename commands rewrite there: the full identifiers in other
   items' `capabilities.yaml`.
8. **The gate's name.** "Records gate" becomes "ledger gate" in what `tcw`
   prints (`tcw/work/advance.py:216` builds it from the constant at
   `tcw/work/model.py:331`), the skills, the guides, this repository's prompts
   and the evals. Its other names, "the records check"
   (`skills/configure/references/work.md:284`) and "the capability-records gate"
   (`docs/capabilities/work/discard-a-work-item`), change too, and so does
   `docs/changelogs/v4.5.0.md`, since 4.5.0 is not published. Upgrade guides and
   the changelogs of published versions keep the old name.
9. **Order.** First the rule, the terms `configuration.md` needs, and
   `configuration.md` itself; then the user reviews it. The other nine guides
   follow.

## Abstraction litmus test

No new operation, and none changes. The gate keeps its behavior; only its
printed name changes. Terms and capabilities are renamed with the existing
`tcw taxonomy rename`, `move` and `tcw capabilities rename`. Those change the
path only; the display name, the description and the text of links to it are
edited by hand.

## Use cases

- **S-2, harness:** Dynamic Prompting is defined by what `tcw` composes, so it
  is true in Claude Code, Codex and Pi. No requirement moves to a Claude-only
  feature.
- **S-3, backend:** the gate runs, and is named, the same way for files and
  Jira.
- **S-9, upgrades:** a script that matches the text `records gate:` stops
  matching. Comments already saved by a forced move keep the old name. Exit codes, which scripts are told to use, do not change. No file
  format or key changes.
- **S-13, records without the work system:** its title and text use the word
  "record" and are brought into line.
- **UC-1 to UC-8:** not affected; no store, project or link is found or read
  differently.

The checklist: questions 1 to 3 and 7 do not apply, since nothing is located,
changed or read across projects. For 4, see S-3; 5, no person is assumed; 6, see
S-2; 8, a single project pays nothing; 9, see S-9; 10, no setup is claimed.

## Acceptance criteria

1. Every heading in the ten guides is the one in its audit's outline, as
   settled in `combined.md`, or is listed with a reason in the implement round.
2. A test fails when a guide's Contents list differs from its headings in text,
   order, level or link. Removing a line, or renaming a heading, makes it fail.
3. Every new, renamed and corrected object in `capabilities.yaml` is in the
   ledgers with a display name that matches its path, `tcw validate` reports no
   errors, and the ledger gate, run by the worktree's own `tcw`, accepts this
   item. Each `changed` object is also compared by eye with the change its audit
   asks for, because a rename elsewhere can alter it and satisfy the gate.
4. In `docs/guide/`, `docs/taxonomy/` and `docs/capabilities/`, a search for
   `record` as a whole word finds only the verb, a name under Non-goals, quoted
   output, or a meaning that is not an object. The implement round lists what
   is left.
5. `docs/development/documentation.md` states design rules 1, 2 and 4, and its
   links to guide headings resolve.
6. A move the gate refuses prints `ledger gate:`, and a search for
   `records gate`, `records check` or `capability-records` in the files named in
   design 8 finds nothing.
7. Each wrong statement listed in `combined.md` is corrected.
8. Every fact cut from a guide is found in the document that owns it. The
   implement round has a table of each passage cut and where the fact now is;
   the reviewer checks every row.
9. The full test suite passes.

### Coverage

| Design | Checked by |
| --- | --- |
| 1 Title rule | criteria 1, 5 |
| 2 Readers | criteria 1, 5; the review reads the new descriptions |
| 3 Outlines | criteria 1, 2 |
| 4 One word | criteria 3, 4, 5 |
| 5 Dynamic Prompting | criteria 1, 3 |
| 6 Moved text | criterion 8 |
| 7 Links | criterion 9, `tests/test_documentation_layout.py:74` |
| 8 Gate's name | criterion 6 |
| 9 Order | the user's review of `configuration.md`, recorded in the implement round |

## Risks

- **A fact is lost while text moves.** Criterion 8 is the guard.
- **Links from outside the repository break.** Accepted by the user; file names
  stay the same.
- **Two names for one thing remain:** "Metadata Layout" and the
  `record-layout` key. The section and the term both name the key.
- **Another session works in this checkout** and TCW-270 changes the AI
  harness, work, command line and Jira guides. Work happens in a worktree, and
  `main` is merged into it before each of those guides is started.
- **4.5.0 is open,** so this work joins it, and the full suite must run again
  before its tags move.
