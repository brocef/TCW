# Spec — Fix the five places where the skills and the README disagree with TCW or are broken

This item is the first of the two parts of TCW-197. TCW-197's spec
(`docs/work/TCW-197-give-each-fact-in-the-guides-and-skills-one-owner-and-remove-the-copies/spec/spec.md`)
holds the background: why facts copied between the guides and the skills
drift, the rules for which document owns which kind of fact, and the user's
decision of 2026-12-10 to fix only the disagreements now. This spec states
what TCW-200 itself changes and how to check it. Line numbers are those of
`main` at `e688125c` (2026-12-11).

> **Decided by the user, 2026-12-11** (these override the text below where
> they differ):
>
> - **The fourth provisioning copy is included.** `skills/setup/references/project.md:133-145`
>   ("Where a clone may go") is cut to the same one sentence and link as the
>   other three (Design and AC-2 cover four copies, not three; plan step 5's
>   "if the user says yes" branch is taken).
> - **The paid evals are skipped.** No eval case is run, before or after.
>   AC-7 is waived by the user; the removed-sentence list (AC-8), checked at
>   review, is the only check that nothing an agent relied on was lost. Plan
>   steps 1 and 8 are not carried out.

## Capability changes

None. No command, key or behavior changes; only text that describes them is
corrected. The capability record closest to D1,
`docs/capabilities/work/adopt-a-jira-ticket/description.md:1`, already says
the list holds "only those `adopt` would accept", so it is right as it
stands. `capabilities.yaml` declares nothing.

## Problem

Five places in the plugin's skills and the README say something different
from what TCW does, or do not display as written. They are D1 to D5 of
TCW-197's spec ("Where the copies already disagree"), checked again against
today's files.

**D1. Which tickets `tcw work tickets list` offers with `inbox-query`.**
`skills/configure/references/jira.md:85-88` says that with
`work.jira.inbox-query` set, the list "offers those and the tickets the query
matches". The code runs the query as one more condition joined with `OR`
(`tcw/work/jira/jql.py:67-70`), then drops every ticket that adopting would
refuse (`tcw/work/jira/tickets.py:56-86`): one in another Jira project
(`:75`), one not at the inbox or the request stage's status (`:77`), one that
already has a TCW Item or belongs to another TCW project (`:79-80`), and one
with a folder already named for its key (`:85`). `docs/guide/jira.md:276-279`
says this correctly. TCW-95 was filed for the same sentence and is still at
`request`, so it has not fixed it.

**D2. Where `tcw project provision` may place a clone.** Three skills each
list the rules, and they differ:

- `skills/configure/SKILL.md:47-55` leaves out that a personal-manifest entry
  needs a `repository` to be fetched from, and that the folder holding the
  owner's repository may not be a hidden folder below the home folder.
- `skills/configure/references/projects.md:195-207` states the first but not
  the second.
- `skills/work/SKILL.md:148-166`, in the exit 5 bullet, states both.

The rules and the ways past a refusal are in `docs/guide/multi-repo.md:516-577`,
"Where a clone may be placed", which states all of them and is the place
they belong (TCW-197's Design 1, rule R3: a command's behavior that no
configuration key controls belongs to the guide).

**D3. Whether TCW needs Node.js.** `README.md:104-105` says Pi's git install
"also installs the repository's Node.js package dependencies, which support
the TCW web app". The packages are the web app's sources and build tools
(`package.json`), but the sentence reads as if the web app needs Node.js to
run. It does not: `README.md:120-121` says every command, `tcw serve`
included, runs on Python alone, and `skills/setup/references/install.md:77-80`
says Node.js is needed only by contributors rebuilding the web assets.

**D4. Two tables that do not display.** In
`skills/configure/references/work.md`, a paragraph sits inside each of two
tables, so the rows after it are not part of the table and show as plain
lines of text:

- "Binding kinds": the paragraph at `:237-240` splits the `generate`,
  `skill` and `command` rows (`:241-243`) off the table at `:232-235`.
- The hook variables: the paragraph at `:315-318` splits the `TCW_FORCED`
  and `TCW_REASON` rows (`:319-320`) off the table at `:306-313`.

TCW-196, now being implemented on branch `impl-196`, repairs the "Binding
kinds" table as part of its own change to that paragraph (TCW-196's plan,
Step 5; commit `ae55276c` on `impl-196`). It does not touch the hook
variables table.

**D5. How an item's folder is named.** Four sentences in the `work` skill
assume the folder always starts with a date:

- `skills/work/references/commands.md:54`: "The folder is `<date>-<words>`";
- `skills/work/references/commands.md:20`, the rename row: "the words after
  the date";
- `skills/work/references/commands.md:121`: "changes the words after the
  date, keeping the date";
- `skills/work/SKILL.md:118`: "changes the words after the date".

In Jira mode the folder starts with the ticket key, as every folder under
this repository's `docs/work/` does. `tcw work rename --help` says `new_name`
is "the new words after the date or key", and `docs/guide/work.md:436-437`
says rename keeps "its date (filesystem) or its ticket key (Jira)".
TCW-197's spec names only the first two; the other two are the same mistake.

### Sweep for more of the same

The sweep covered the whole repository outside `docs/work/`, `node_modules/`
and worktrees.

- **D1:** every Markdown file naming `inbox-query`. Outside release notes,
  changelogs and migration documents (records of the past, left alone), only
  `skills/configure/references/jira.md` says it wrong. `personal.md:237` is a
  table row with no claim; the guide and the capability record are right.
- **D5:** `after the date`, `keeping the date` and `<date>-<words>`. Only
  the four sentences above. `docs/lifecycle/abstraction.md:59` and
  `docs/migration-guide-2.8-to-3.0.0.md:1499` already say "date or key".
  `skills/documentation-sync/references/release-notes-and-changelogs.md` has
  the same mistake in other words; TCW-94 covers it.
- **D2:** `home folder`, `place a clone` and `may place`. This found a
  **fourth copy** that TCW-197's spec does not list:
  `skills/setup/references/project.md:133-145`, "Where a clone may go". It
  gives one of the two ways past a refusal incompletely: it says to add the
  entry to "the owner's `.tcw/tcw-manifest.local.yaml`", where the guide
  (`multi-repo.md:569-571`) also allows the active project's own manifests.
  This item leaves it as it is, for the reason in Non-goals; Notes, "Open",
  puts the choice to the user.
- **D4:** a check over every Markdown file in `skills/`, `docs/guide/` and
  `README.md` for a table row that follows a non-table line (the check is in
  the plan, step 3). It reports `work.md:241` and `:319` only.

## Goals

1. D1 to D5 are gone, and the corrected text says what TCW does.
2. The three skill copies of the provisioning rules named in the request
   become one sentence each and a link to the guide, so they cannot drift
   from it again.
3. Nothing an agent relied on is lost: every sentence removed from a skill
   is listed with where its fact now lives, and the eval cases for the two
   changed skills pass at least as often after the change as before.

## Non-goals

- The other overlaps between the guides and the skills (O1–O6, O8–O25 of
  TCW-197's spec). The user chose on 2026-12-10 to bring them into line only
  when each section is next edited.
- The rules, the guards and the documentation entries of TCW-197's
  Design 1 and 5. They are TCW-201, the second part.
- **The fourth provisioning copy, in `skills/setup/references/project.md`.**
  The request names three files, and the user approved paid evals for the
  `configure` and `work` skills only (B11, B1, B2, B9). Changing the `setup`
  skill would add eval case B12 and three more runs before and after. Notes,
  "Open", asks the user whether to add it.
- The same folder-name mistake in
  `skills/documentation-sync/references/release-notes-and-changelogs.md`
  (TCW-94).
- Whether the code for `inbox-query` should change (TCW-95). This item makes
  the text say what the code does today.
- Any change to the CLI, its `--help` text, a message, a configuration key, a
  test's expectations, or a file's location.
- Sample `tcw` output in `README.md` or the guides (TCW-192).
- The "Binding kinds" table's paragraph text. TCW-196 rewrites it; this item
  does not reword it (Design, D4).

## Design

Each fix below is numbered as its disagreement is, so the coverage table can
refer to it.

**D1.** In `skills/configure/references/jira.md`, `work.jira.inbox-query`,
replace the sentence "With `inbox-query`, it offers those and the tickets the
query matches." with text saying that the query adds the tickets it matches,
and that either way the list holds only tickets adopting would accept: in
this Jira project, at the inbox or the request stage's status, with no TCW
Item, not another TCW project's, and with no folder already named for the
key. Each condition is one of the filters at `tickets.py:75-85`. This is the
key's own rule, so it stays in the key reference rather than becoming a link.
The item then comments on TCW-95 that the text now says what the code does,
leaving TCW-95 only the question of whether the code should change. If
TCW-95 has fixed the sentence by the time this item is implemented, D1 is
done and nothing is written.

**D2.** Each of the three copies keeps its sentences up to "`tcw project
provision` fetches it" (with the conditions it already states for that), and
replaces the placement rules and the ways past a refusal with one sentence:
where provisioning may place a clone is limited, and when it refuses, report
the refusal, do not retry, and offer the user the ways past it that the guide
lists, linking to
`docs/guide/multi-repo.md#where-a-clone-may-be-placed` by the relative path
right for each file. The sentence lists none of the cases and none of the
ways past. In `skills/work/SKILL.md`, which today names the guide as plain
text, it becomes a link, as `skills/configure/SKILL.md` already writes it,
keeping the words "in the TCW repository".

**D3.** Replace `README.md:104-105` with wording that keeps both facts and
removes the misreading: a git install also installs the Node.js packages the
repository lists, which only rebuild the web app from its sources; TCW
itself, `tcw serve` included, needs no Node.js; a local-path install uses the
checkout directly.

**D4.** Repair the hook variables table by moving the paragraph that begins
"`TCW_SLUG` keeps the name slug" to just after the `TCW_REASON` row, word for
word, and padding the two rejoined rows to the column widths of the rows
above them. The "Binding kinds" table is repaired by TCW-196, which also
rewrites the paragraph inside it; this item does not edit that table, so the
two changes do not collide. If TCW-196 has not reached `main` when this item
is ready to merge, the implementer asks the lead whether to wait for it or to
repair the table here by moving the paragraph word for word (plan, step 12).

**D5.** Make the four sentences say what `--help` and the guide say:

- `commands.md:54`: the folder is its date (filesystem) or its ticket key
  (Jira), then the title's words;
- `commands.md:20`: "the words after the date or ticket key";
- `commands.md:121`: "changes the words after the date or ticket key,
  keeping it";
- `SKILL.md:118`: "changes the words after the date or ticket key".

**Removed sentences.** Every sentence the change removes from or replaces in
a skill is listed in the implement round with the file and line it was at,
the sentence, and where its fact now lives (a heading in a guide or the key
reference) or why it is no longer true. D4 moves a paragraph and removes no
sentence.

**Evals.** Before any skill is edited and again after, the eval cases for the
`configure` skill (B11) and the `work` skill (B1, B2, B9) are run in the
with-skill arm only, three times each. The no-skill arm never reads skill
text, so it cannot show a change. The runner runs every arm of a case and has
no option for one arm, so the plan calls its `run_one` function directly; no
`--arm` option is added. The runs cost money (24 Claude Code sessions in
all), so the implementer asks the user at that step and runs nothing without
a yes. No eval case exercises a provisioning refusal, so for D2 the
removed-sentence list is the only check.

## Abstraction litmus test

No new operation, and no operation changes. This item edits text in four
skill files and the README. The backend interface (`tcw/work/backend.py`),
every command and every configuration key are untouched. D1 describes what
`inbox()` already does in Jira mode; it adds nothing a filesystem store would
need.

## Use cases

- **UC-1 (a single project):** no cost. Nothing a project configures, runs or
  sees from the CLI changes. D3 removes a reason to think Node.js must be
  installed; D4 makes two reference tables readable.
- **UC-2, UC-3, UC-4, UC-6 (related projects):** the provisioning guidance in
  the `configure` and `work` skills becomes one sentence and a link, so an
  agent there reads the complete rules from the guide instead of an
  incomplete copy. The copy in the `setup` skill stays (Non-goals).
- **UC-5 (a shared Jira project):** D1 now says that the list leaves out a
  ticket another TCW project owns, which is the case this setup depends on.
- **S-2 (which agent harness):** a skill's link to a guide works only where
  the guide is installed beside it. TCW-197's spec found `docs/guide/` in the
  installed Claude Code and Codex plugin copies; Pi installs from a git clone
  or a local checkout of the whole repository (`README.md:96`, `:100`) and was
  not checked on a real install (TCW-197's Risk R2). The `configure` skill
  already links into `docs/guide/`; this item adds the same kind of link to
  `skills/work/SKILL.md`. The sentence beside each link still tells the agent
  what to do (report, do not retry, offer the ways past), so an agent that
  cannot open the guide still acts correctly. No stage prompt changes.
- **S-3 (which backend):** D5 corrects text that was wrong only in Jira mode.

Checklist (`docs/use-cases.md:800-830`): 1–4 and 7–10 do not apply, because
no command, file format, key or test setup changes. 5: no assumption about
who is present changes; the D2 sentence still has the agent report and offer,
not decide. 6: answered under S-2.

## Acceptance criteria

Each criterion names the TCW-197 criterion it comes from.

- **AC-1 (D1; TCW-197 AC-2).** The `work.jira.inbox-query` entry of
  `skills/configure/references/jira.md` no longer says the list offers every
  ticket the query matches, and names each filter of `inbox()`
  (`tcw/work/jira/tickets.py:75-85`): Jira project, inbox or request status,
  no TCW Item and not another TCW project's, no folder named for the key. A
  comment on TCW-95 says the text was corrected and what is left there. If
  TCW-95 fixed the text first, the implement round says so and nothing is
  written.
- **AC-2 (D2; TCW-197 AC-2).** `skills/configure/SKILL.md`,
  `skills/configure/references/projects.md` and `skills/work/SKILL.md` each
  hold one sentence on a provisioning refusal (report it, do not retry, offer
  the ways past) and a link to
  `docs/guide/multi-repo.md#where-a-clone-may-be-placed`, and list none of
  the cases: `grep -n "hidden\|home folder\|tcw-manifest.local.yaml"` on the
  three files finds no line of the placement rules. `link_problems` from
  `tests/test_docs_describe_3_0.py` reports nothing for any of the three
  files.
- **AC-3 (D3; TCW-197 AC-2).** `README.md`'s Pi section no longer suggests
  the web app or TCW needs Node.js; it says what the packages are for and
  that `tcw serve` needs no Node.js, in agreement with `README.md`'s CLI
  section and `skills/setup/references/install.md`.
  `test_the_web_app_and_the_cli_requirements_do_not_need_node` passes.
- **AC-4 (D4; TCW-197 AC-2).** The split-table check of the plan's step 3
  prints nothing for `skills/`, `docs/guide/` and `README.md`: the hook
  variables table has eight rows and the "Binding kinds" table five, each one
  table. This item's diff does not change the wording of the "Binding kinds"
  paragraph.
- **AC-5 (D5; TCW-197 AC-2).** The four sentences say the folder starts with
  the date (filesystem) or the ticket key (Jira).
  `grep -rn "after the date\|keeping the date\|<date>-<words>" skills docs/guide README.md agents`
  finds only lines that also name the key.
- **AC-6 (no other copy disagrees; TCW-197 AC-2).** No skill, guide or
  README states D1, D3, D4 or D5 differently from the corrected text, per the
  sweep above repeated after the change. For D2, the one known exception is
  `skills/setup/references/project.md` (Non-goals); the implement round
  records whether the user chose to leave it or to add it.
- **AC-7 (evals; TCW-197 AC-9).** Cases B11, B1, B2 and B9 are each run in
  the with-skill arm three times before the first skill edit and three times
  after the last, after the user said yes. Every run's `timing.json` has no
  `isolation_problems`. The implement round holds a table, per case and per
  assertion, of runs passed before and after, out of three each, with capped
  runs shown as capped; after is at least before for every assertion, or the
  round explains each drop from the transcripts and the item stops for the
  user before review. If the user says no, the round says so and this
  criterion stays open for the user.
- **AC-8 (removed sentences; TCW-197 AC-11).** The implement round lists
  every sentence removed from or replaced in a skill, with the file and line
  it was at, the sentence, and where the fact now lives (naming the bullet
  of "Where a clone may be placed" for each D2 sentence) or why it is no
  longer true. Every removed line that `git diff main -- skills` shows is
  covered by a row. Review checks each row against the files.
- **AC-9 (nothing else changes; TCW-197 AC-2 and AC-3).** No file is added to
  or removed from `skills/` or `docs/guide/`, no heading changes, no test file
  changes, and the whole suite passes when run as CI runs it (bare
  `pytest`). The near-copy scan of TCW-197 (`resources/near_copy_scan.py`)
  reports no pair after the change that it did not report before.

### Coverage

The axes are the five fixes of the Design, plus the removed-sentence list
and the evals.

| AC   | D1                   | D2                           | D3                         | D4                     | D5                  | Removed sentences      | Evals            |
| ---- | -------------------- | ---------------------------- | -------------------------- | ---------------------- | ------------------- | ---------------------- | ---------------- |
| AC-1 | sentence, TCW-95 comment | —                        | —                          | —                      | —                   | —                      | —                |
| AC-2 | —                    | grep, `link_problems`        | —                          | —                      | —                   | —                      | —                |
| AC-3 | —                    | —                            | README test, reading       | —                      | —                   | —                      | —                |
| AC-4 | —                    | —                            | —                          | split-table check      | —                   | —                      | —                |
| AC-5 | —                    | —                            | —                          | —                      | grep                | —                      | —                |
| AC-6 | sweep                | sweep, setup exception       | sweep                      | sweep (split-table check) | sweep            | —                      | —                |
| AC-7 | n/a: B11 sets up documentation entries, not Jira (`evals/evals.json:955`) | n/a: no case exercises a refusal | n/a: no case reads the README | n/a: no case reads `work.md`'s tables | B1, B2, B9 read the `work` skill | — | B1, B2, B9, B11 |
| AC-8 | row for the replaced sentence | rows, one per removed sentence | n/a: not a skill    | n/a: a move, no sentence removed | rows for the four sentences | `git diff main -- skills` | — |
| AC-9 | suite                | suite, near-copy scan        | suite                      | suite                  | suite               | —                      | —                |

A dash means the criterion has nothing to say about that column.

## Risks

- **R1. A removed sentence was steering an agent.** Only the D2 copies are
  cut; D1 and D5 replace wrong sentences with right ones. The
  removed-sentence list (AC-8) is checked at review; the evals (AC-7) are a
  second check, but none covers a provisioning refusal.
- **R2. Pi, assumed rather than checked.** If a Pi install lacked
  `docs/guide/`, the new link in `skills/work/SKILL.md` would not open. The
  sentence beside it still says what to do.
- **R3. Collision with TCW-196.** Both items edit
  `skills/configure/references/work.md` and `skills/configure/SKILL.md`.
  This item does not touch the "Binding kinds" table, and its other edits to
  those files are in different paragraphs from TCW-196's; it rebases on
  `main` before merging.
- **R4. The evals are noisy.** Three runs each may differ by chance. A drop
  is read from the transcripts before it is blamed on the change (AC-7).

## Notes

### Decided

- 2026-12-11, the user: the branch is merged into `main` only after review
  and qa both accept, just before the move to `completed`.
- 2026-12-11, the user: items are moved with `tcw work advance` from the
  primary checkout.
- 2026-12-11, the user: the paid eval runs (B11, B1, B2, B9; three before
  and three after; with-skill arm only; by calling the runner's `run_one`
  directly, with no new `--arm` option) are run only after asking the user,
  at that step. Superseded the same day: the user skipped the evals (AC-7
  waived).
- 2026-12-11, the user: the fourth provisioning copy,
  `skills/setup/references/project.md:133-145`, is included.

### Open

- Nothing. The fourth provisioning copy and the evals were decided by the
  user on 2026-12-11 (top of this spec).

### Corrections to TCW-197

- TCW-197's spec names two of the four D5 sentences; its plan already found
  the other two. This spec names all four.
- TCW-197's spec lists three copies of O7; there is a fourth, in the `setup`
  skill (above).
- TCW-197's plan repairs the "Binding kinds" table in this item. TCW-196
  repairs it first, so this item repairs only the hook variables table.
