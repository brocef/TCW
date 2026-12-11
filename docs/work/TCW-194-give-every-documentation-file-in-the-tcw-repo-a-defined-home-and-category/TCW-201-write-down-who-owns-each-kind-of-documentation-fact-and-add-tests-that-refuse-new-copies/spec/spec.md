# Spec — Write down who owns each kind of documentation fact, and add tests that refuse new copies

This is child 2 of TCW-197 ("Give each fact in the guides and skills one owner,
and remove the copies"). Most of the design was settled there, and this spec
does not decide it again. It cites:

- **TCW-197's spec**, at `docs/work/TCW-197-…/spec/spec.md`: Design 1 (the
  ownership rules R1–R6, R3k and R3x, the test for R3 against R3x, the
  defaults rule, the "one sentence and a link" rule), Design 1a (which side
  owns each section of the configuration reference), Design 5 (the three
  guards), and "Scope (decided by the user, 2026-12-10)", which chose the
  smaller scope: write the rules down and add the guards, but do not sweep the
  existing overlaps O1–O25.
- **TCW-197's plan**, `docs/work/TCW-197-…/plan/plan.md`, "Child 2 — the rules
  and the guards" (steps 2.1–2.12), which this item's plan follows.
- **The user's decision of 2026-12-11**, a comment on this item: add a small
  test that fails when a Markdown table is split by a paragraph in its middle
  (the D4 problem of TCW-197's spec).

Every file and line cited below was checked against `main` at `10ae75dc`
(2026-12-11), after TCW-192, TCW-195, TCW-196 and TCW-200 had landed. "What
changed since TCW-197's spec" in Notes lists where that moved things.

## Capability changes

None. Nothing a user of TCW runs, configures or sees changes. The changes are
to this repository's contributor documentation, its tests, the documentation
entries in its own `.tcw/tcw-config.yaml`, and one example sentence in a
built-in procedure (Design 6), whose meaning does not change.
`capabilities.yaml` declares nothing.

## Problem

TCW-197's spec, "Problem", describes the copies between the guides, the README
and the skills, and the three of them that drifted apart (D1, D2, D5).
TCW-200 has since fixed the five disagreements. What is left is that nothing
stops the next copy:

1. **The ownership rules are written nowhere a contributor reads.** They exist
   only in TCW-197's spec. `docs/development/documentation.md`, the rules
   document TCW-195 created, says where each kind of file goes
   (`docs/development/documentation.md:1-21`), but not which document owns a
   fact that both a guide and a skill could hold.
2. **The link check skips most headings.** `link_problems`
   (`tests/test_docs_describe_3_0.py:215-241`) checks the `#heading` part of a
   link only when the target is the linking document itself or is in
   `owned_paths()` (`:236`), and `owned_paths()` (`:62-72`) holds the README,
   eight of the nine guides (`web-viewer.md` is left out at `:68-69`), three
   lifecycle prompt files, the `configure` skill and the configuration
   reference. TCW-195's whole-repository link check
   (`tests/test_documentation_layout.py:58-77`) calls the same function, so it
   has the same gap. Today, 223 links outside `docs/work/` carry a `#heading`
   part; 139 point into their own document, 76 into a document in
   `owned_paths()`, and 8 are not checked at all: one from
   `.tcw/prompts/lifecycle/harness.md:19` into `skills/work/SKILL.md`, one from
   `skills/work/SKILL.md:26` into `skills/work/references/commands.md`, and six
   into `examples/README.md#samples-in-the-guides` (from `README.md:303`,
   `docs/guide/cli.md:175`, `configuration.md:298`, `multi-repo.md:278`,
   `taxonomy-and-capabilities.md:33` and `work.md:302`). All 8 resolve today.
   A skill that links to a guide's heading, which the ownership rules ask
   skills to do, is checked only if the guide is not `web-viewer.md`; a link
   into another skill, an agent definition, `CONTRIBUTING.md`,
   `docs/development/` or `docs/upgrading/` is never checked.
3. **Nothing catches a close copy.** No test compares a skill's wording with a
   guide's. Measured today with the measure of Design 3 below, four pairs
   reach the threshold, besides the "Version check" paragraph that 14 skills
   share on purpose:
   - `skills/configure/references/work.md:281` and
     `docs/guide/configuration.md:418`: 1.00 (the paragraph defining a hook);
   - `skills/capabilities/SKILL.md:33` and `skills/taxonomy/SKILL.md:71`: 0.84
     (the "Web editing" note);
   - `skills/configure/references/projects.md:128` and
     `docs/guide/multi-repo.md:197`: 0.83 (the `.tcw/tcw-manifest.local.yaml`
     list item);
   - `skills/configure/references/stores.md:94` and
     `docs/guide/taxonomy-and-capabilities.md:369`: 0.82 (the `state-file`
     list item).

   The next scores are 0.76 (`skills/configure/references/jira.md:193` and
   `docs/guide/jira.md:222`), 0.75 and 0.74. These are the same four pairs
   TCW-197's spec found; only their line numbers moved.
4. **Two documentation entries ask for copies, and three do not ask for
   links.** `.tcw/tcw-config.yaml:81-87` (`Skill-Driven-Component`) tells an
   agent to "always update the matching skill whenever the component it
   drives changes — its CLI surface, model/fields, lifecycle, or guardrails",
   which is an instruction to copy command options into skills. The entries
   `Guide-Topic-Change` (`:53-61`), `Jira-Change` (`:48-52`) and
   `Configuration-Key-Change` (`:88-92`) say what to update but not to link to
   the owner rather than restate. The built-in documentation-sync procedure
   quotes the `Skill-Driven-Component` wording word for word as its example of
   a project's own trigger (`tcw/work/procedures/documentation-sync.md:14`),
   so it would go stale the moment the entry is reworded.
5. **Nothing catches a split table.** The D4 problem: a paragraph placed in
   the middle of a Markdown table cuts the rows after it off, and they show as
   stray text. Two such tables in `skills/configure/references/work.md` were
   repaired by TCW-196 (`67bbd3d6`) and TCW-200 (`20ce593c`); nothing stops a
   third. Run against the file as it stood before those repairs
   (`git show 67bbd3d6^:skills/configure/references/work.md`), the check of
   Design 5 reports lines 241 and 319, the two split tables, and nothing else.
   Run today over every Markdown file outside `docs/work/` (601 files), it
   reports nothing.

## Goals

1. The ownership rules of TCW-197's Design 1 and 1a are written into
   `docs/development/documentation.md`, where the documentation entries send
   anyone editing a guide, a skill or the configuration reference.
2. Every `#heading` part of a link into a Markdown file is checked, from every
   Markdown file the whole-repository link check reads.
3. A new close copy between a skill and a guide, the README or another skill
   fails the suite; the known ones are listed, each with its reason, and the
   list cannot go stale.
4. The documentation entries say to link to a fact's owner rather than restate
   it, and name where the rules are.
5. A Markdown table split by a paragraph fails the suite.

## Non-goals

- **Changing any skill, guide or README text.** No overlap O1–O25 is swept
  (TCW-197, Scope). The four close copies stay, on the allowed list, until
  their sections are next edited. This item runs no evals, because it changes
  no skill text (TCW-197 AC-9).
- **Catching a reworded copy.** Guard 2 sees only close wording; the rules and
  review are what catch a reworded one (TCW-197 Design 5.2, "What it cannot
  catch").
- **The other parts of TCW-203.** Its items 1 (the folder-map reader stops at
  the first line without `|`), 2 (the bound prompt files are listed from the
  configuration), 4 (two old path prefixes the moved-path check leaves out)
  and its cosmetic table padding stay with TCW-203. Only its item 3 moves here
  (Design 2).
- **Changing `tests/test_exit_code_tables.py`.** `commands.md` keeps its
  exit-code table until it is next edited (TCW-197 AC-8).
- **A timing assertion in the suite.** The near-copy test's run time is
  measured and recorded, not asserted: a slow CI machine would fail it for a
  reason unrelated to the documents (TCW-197 plan, step 2.8).
- **Generating skills from guides, or the reverse** (rejected in TCW-197
  Design 5).

## Design

### 1. The ownership rules, written into the rules document

A new section, `## Who owns each kind of fact`, is added at the end of
`docs/development/documentation.md`, after `## Adding a row` (`:149`). It is
not placed under `## The folder map` (`:81`), whose table
`tests/test_documentation_layout.py` parses. It holds, in plain language:

1. **The table of rules** R1, R2, R3, R3k, R3x, R4, R5 and R6, with the
   columns "Kind of fact", "Owner" and "Any other place holds", as in TCW-197
   Design 1. One wording changes because TCW-192 has landed: R6's owner is the
   example projects under `examples/`, and a guide or the README shows a
   sample only as a block run in one of them and marked
   `<!-- tcw-example: <folder> -->` (the convention in `examples/README.md`,
   "Samples in the guides", whose shape `tests/test_doc_samples.py` checks).
2. **The test for R3 against R3x**: if changing a configuration key changes
   the behavior, its exact rules belong to the key reference (R3x); if no key
   changes it, they belong to the guide (R3), and the guide keeps why the
   behavior exists either way.
3. **The defaults rule**: a guide states no default value; it links to the
   key's heading, which states it. The example given is today's
   `docs/guide/configuration.md:451-452` ("300 seconds by default", "64 KiB by
   default"), which stays as it is until that section is next edited.
4. **The "one sentence and a link" rule**, including that the sentence states
   no default, error text, list of options or list of cases.
5. **The table of TCW-197 Design 1a**, each row naming the reference section
   by its heading and file, not by a line number. Every heading it names was
   checked to exist today (for example `## Binding kinds` at
   `skills/configure/references/work.md:226`, `## Fetching a related project`
   at `skills/configure/references/projects.md:195`). Where a row names the
   guide's side, it names the guide's heading too (for example
   `docs/guide/multi-repo.md`, `### Where a clone may be placed`), as a link,
   so Guard 1 checks it.
6. **That the existing copies are brought into line when their section is
   next edited**, and that a guide and a skill both holding a fact is not a
   failure until then (the user's choice of scope, TCW-197).
7. **The guards**: a short paragraph naming `tests/test_one_owner_per_fact.py`
   (Guard 2), saying it catches only close wording and how to add an entry to
   its allowed list, and naming the split-table test (Design 5).

The document's opening paragraph (`:3-7`) gains one sentence saying it also
says which document owns each kind of fact.

### 2. Guard 1: every link's heading is checked

Two changes in `tests/test_docs_describe_3_0.py`:

1. **`link_problems` checks the heading of every link into a Markdown file.**
   The condition at `:236` changes from "the target is this document or is in
   `owned_paths()`" to "the target is this document or is an existing file
   whose name ends in `.md`". A link with a `#` part into anything else (a
   folder, a YAML file, a Python file) is still checked only for the file's
   existence. Because `tests/test_documentation_layout.py` calls the same
   function for every Markdown file outside `docs/work/` (`:58-77`), this
   reaches every skill, agent definition, guide, `CONTRIBUTING.md`,
   `docs/development/`, `docs/upgrading/` and `examples/README.md` as a
   target. Measured today: the 8 links named in Problem 2 all resolve, and the
   whole check still finds only the two links listed in `KNOWN_BROKEN`
   (`tests/test_documentation_layout.py:34-43`).
2. **`owned_paths()` widens** as TCW-197 Design 5.1 and AC-5 say: besides
   everything it holds now, every `*.md` under `skills/` (at any depth), every
   `*.md` in `agents/`, and every `*.md` in `docs/guide/`, with the
   `web-viewer.md` exclusion (`:68-69`) dropped. That is 47 files, 27 more
   than today. `owned_paths()` no longer decides which headings are checked
   (change 1 does), so what widening it adds is the 2.x-vocabulary scan
   (`:132-135`), the command-exists scan (`:299-303`) and the per-file link
   test (`:244-247`) over the 27 new files. All three pass over them today
   (measured 2026-12-11: no problem). `test_the_scans_read_exactly_the_owned_documents`
   (`:80-102`) pins the new set, written out.

Two texts in the same file go stale and are corrected: the module docstring
(`:1-22`), which says an anchor is checked only "into an owned document", and
the docstring of `test_harness_points_at_where_a_subagent_is_never_required`
(`:360-364`), which says "the link check above reads anchors only in owned
documents, and the work skill is not one". That test's assertions stay: they
check what the sentence says, not only that its link resolves.

**This takes over item 3 of TCW-203.** TCW-203's item 3 asks that anchors into
`CONTRIBUTING.md`, `docs/development/`, `docs/upgrading/` and the other skills
be checked. TCW-197's Guard 1 (widening `owned_paths()`) would have covered
only the skills, agent definitions and guides; change 1 covers every Markdown
target, so it covers TCW-203's item 3 completely and adds nothing that item
asked to be left out. This item does not edit TCW-203. Its implement round, and
a comment on TCW-203 posted when this item completes, say that item 3 is done
here so TCW-203 can drop it.

**Rejected:** listing more folders in `owned_paths()` (the README, guides,
skills, `CONTRIBUTING.md`, `docs/development/`, `docs/upgrading/`,
`examples/`, …). It would also run the vocabulary and command scans over
history and release notes, which name 2.x commands on purpose, and a list of
folders is what let these anchors go unchecked in the first place.

### 3. Guard 2: the near-copy test

A new file, `tests/test_one_owner_per_fact.py`, built from
`docs/work/TCW-197-…/resources/near_copy_scan.py` with every parameter as
TCW-197 Design 5.2 fixes it:

1. **Files:** every `*.md` under `skills/` (at any depth), every `*.md` in
   `docs/guide/`, and `README.md`.
2. **Paragraphs:** text separated by blank lines; each list item is a
   paragraph of its own; fenced code blocks, table rows, headings and a
   leading YAML front-matter block are left out; a paragraph of fewer than 20
   words is left out.
3. **Normalization:** lowercase; a Markdown link becomes its link text; the
   words are the runs of letters, digits and underscores (`[a-z0-9_]+`).
4. **Measure:** each paragraph becomes the set of its runs of 5 consecutive
   words; two paragraphs score the number of runs they share divided by the
   number in the smaller set.
5. **Pairs compared:** a skill paragraph against a guide paragraph, a README
   paragraph, or a paragraph in another skill file. Never two paragraphs of the
   same file; never two paragraphs that are both from guides or the README.
6. **Threshold:** a pair scoring 0.8 or more is reported.
7. **Allowed list:** entries in the test, each with its reason (below).
8. **Stale entries:** an allowed entry that matches no reported pair fails the
   test, naming the entry to delete.

The script skips any 5-word run shared by more than 50 paragraphs. Design 5.2
states no such limit, so the test does not have one. Measured today it makes
no difference: no run is shared by more than 50 paragraphs, and the scan finds
the same pairs with or without the skip (1017 paragraphs, 0.03 seconds).

**The allowed list** is matched by text, not by line number, so an entry
survives lines moving. Each entry names two files, a phrase each file's
paragraph contains, and a reason. A phrase is compared after the same
normalization as item 3, so line wrapping and Markdown marks do not matter,
and it must match exactly one paragraph in its file; matching none or several
fails the test, naming the entry. The entries:

| Entry | Files | Reason |
| --- | --- | --- |
| "Version check" | any two `skills/*/SKILL.md` whose paragraphs begin with the words "version check" | Each skill must stand alone in every harness (`.tcw/prompts/lifecycle/harness.md`), so the copy is deliberate. |
| The hook definition | `skills/configure/references/work.md` and `docs/guide/configuration.md` | not yet swept: removed when its section is next edited |
| "Web editing" | `skills/capabilities/SKILL.md` and `skills/taxonomy/SKILL.md` | the same |
| The personal manifest | `skills/configure/references/projects.md` and `docs/guide/multi-repo.md` | the same |
| The `state-file` layout | `skills/configure/references/stores.md` and `docs/guide/taxonomy-and-capabilities.md` | the same |

The "Version check" entry is a rule rather than one pair: it allows every pair
of such paragraphs (91 pairs among the 14 skills today), and it is stale only
when fewer than two skills have the paragraph.

**Where the function boundary is:** the measure is a function that takes
`{path: text}` and returns the reported pairs, so the failure tests can feed
it made-up text. A failure names both files, both paragraphs' first lines and
the score, and says to link to the owner (naming
`docs/development/documentation.md#who-owns-each-kind-of-fact`) or, for a
deliberate copy, to add an allowed entry with its reason.

**The threshold, checked again:** today's scores above 0.7 are 1.00, 0.84,
0.83, 0.82, then 0.76, 0.75 and 0.74, so 0.8 still falls in the gap between
0.82 and 0.76 that TCW-197 chose it for, and no pair sits within 0.02 of it.

### 4. Guard 3: the documentation entries

In `.tcw/tcw-config.yaml`, each entry keeps its `path` and `trigger`, so
`DOCUMENTATION` in `tests/test_repo_lifecycle.py:45-57` does not change:

1. **`Skill-Driven-Component`** (`:81-87`): the sentence "Always update the
   matching skill whenever the component it drives changes — its CLI surface,
   model/fields, lifecycle, or guardrails — so the skill never drifts from the
   tool." is replaced: update the matching skill when what an agent must do
   changes (when to act, what to decide, in what order); for what a command or
   key is, link to its `--help`, a guide or the configuration reference rather
   than restating it. The sentence about `configure` stays.
2. **`Guide-Topic-Change`** (`:53-61`) gains: link to the configuration
   reference for a key's exact rules, its default and the behavior it controls,
   rather than restating them.
3. **`Jira-Change`** (`:48-52`) gains the same clause, because
   `docs/guide/jira.md` is outside `Guide-Topic-Change`.
4. **`Configuration-Key-Change`** (`:88-92`) gains: link to the topic guide
   for a concept rather than restating it.
5. **All four** name `docs/development/documentation.md`, "Who owns each kind
   of fact", as where the rules are, and say that a section already holding a
   copy is brought into line when it is edited.
6. **`Documentation-Layout-Change`** (`:42-47`), the entry for the rules
   document itself, says the document also holds the ownership rules, and
   gains "or when who owns a kind of fact changes" among its reasons to update.
   TCW-197 did not list this entry, because the rules document did not exist
   when it was written; without the change, the entry describes the document
   as holding only the folder map.

`tests/test_repo_lifecycle.py` checks, beside
`test_the_documentation_entries_are_those_of_design_6_4` (`:135-142`), one
phrase of each new clause, and that each of the four entries of items 1–4
names `docs/development/documentation.md`.

### 5. The split-table test

A new file, `tests/test_markdown_tables.py`, with one function that takes a
document's text and returns the line numbers of rows cut off from their table,
and one test that runs it over every Markdown file the whole-repository link
check reads: the listing of `markdown_files()`
(`tests/test_documentation_layout.py:46-55`), outside `docs/work/`.

**The rule**, the one TCW-197's plan used as a proof command (its step 1.3):
outside fenced code, a line is reported when

1. it starts, after any spaces, with `|` (a table row);
2. the line before it does not start with `|` (it may be blank, a paragraph,
   or the start of the file); and

(Revised at review, 2026-12-11: the first wording said "is not blank and does
not start with `|`", which missed a paragraph with blank lines around it in
the middle of a table, the commonest way to split one. The wider rule still
reports nothing today and still reports lines 241 and 319 at `67bbd3d6^`.)
3. the line after it is not a separator row (a line made only of `|`, `-`,
   `:` and spaces, holding at least one `-`), which would make it the header
   of a new table.

A fence is a line starting, after any spaces, with three backticks or three
tildes; the text between an opening fence and its closing fence is skipped.

**Scope:** the user's decision names "the skills or guides". The test reads
every Markdown file outside `docs/work/` instead, because the rule finds
nothing today in any of them (601 files, measured 2026-12-11), so the wider
scope costs nothing now and catches the same breakage in `CONTRIBUTING.md`,
`docs/development/` and `docs/upgrading/`. `docs/work/` is left out because
its documents are records of past work: two old plans hold rows the rule
reports (`docs/work/TCW-107-…/plan/plan.md:459`,
`docs/work/TCW-116-…/plan/plan.md:389`), and records are not edited to satisfy
a later rule. If the user wants exactly the decided scope, the listing
narrows to `skills/`, `docs/guide/` and `README.md` and nothing else changes.

It is a separate file, not part of `tests/test_documentation_layout.py`,
because TCW-203 edits that file.

### 6. The built-in procedure's example

`tcw/work/procedures/documentation-sync.md:14` stops quoting the
`Skill-Driven-Component` description. It keeps naming the trigger as its
example of a project's own trigger, and says what it is for in a few words
that do not repeat either the old or the new wording: a trigger for changes to
what one of TCW's skills must teach an agent. That removes the copy Problem 4
found, and does not create a new one of the reworded entry. Nothing else in
the procedure changes. This is the only change under `tcw/`; it is package
text, and no code changes.

## Abstraction litmus test

No new operation, and no operation changes. This item adds a section to a
contributor document, changes tests, rewords documentation entries in this
repository's configuration, and changes one example sentence in a built-in
procedure. The backend interface (`tcw/work/backend.py`) and every command are
untouched.

## Use cases

- **UC-1 (a single project) and every other case (UC-2 to UC-6):** none of
  them changes. The only text a user's project sees differently is the
  example sentence in the built-in documentation-sync procedure (Design 6),
  which describes TCW's own entries, not the user's; the procedure's rules
  are the same. The guards and the reworded entries apply to this repository
  only.
- **S-2 (which agent harness):** the documentation entries are printed by
  `tcw work docs` and included in `tcw work stage prompt plan` and
  `implement`, which behave the same under Claude Code, Codex and Pi; nothing
  depends on a Claude-only feature.

Checklist (`docs/development/use-cases.md:808-838`): 1–5 and 7–10 do not
apply, because no command, key, file format, backend behavior or harness
mechanism changes. 6: the stage prompt alone carries the reworded entries
(above).

## Acceptance criteria

Numbered for this item. The TCW-197 criterion each comes from is in brackets.

- **AC-1** [TCW-197 AC-12]. `docs/development/documentation.md` has a section
  `## Who owns each kind of fact`, placed after `## Adding a row`, that holds
  the seven parts of Design 1. The reviewer checks it against TCW-197 Design 1
  and 1a, and that R6 is worded as Design 1.1 says. Every link it adds
  resolves, headings included (Guard 1 checks this), and
  `tests/test_documentation_layout.py` passes.
- **AC-2** [TCW-197 AC-5]. `link_problems` reports a link whose `#heading`
  part matches no heading of the Markdown file it points into, whichever
  Markdown file that is. Tests show it reporting such a link from a skill into
  a guide (`../../docs/guide/multi-repo.md#no-such-heading`, as
  `skills/work/SKILL.md`), into another skill, and into `CONTRIBUTING.md`; and
  reporting a skill's link to a guide file that does not exist as "no such
  file". A test shows a link with a `#` part into a file that is not Markdown
  is not reported when the file exists. A mutation check is recorded in the
  implement round: with the condition of Design 2.1 put back to the
  `owned_paths()` one, the `CONTRIBUTING.md` test fails because the heading is
  no longer checked.
- **AC-3** [TCW-197 AC-5, AC-8]. `owned_paths()` holds the 47 files of
  Design 2.2, and `test_the_scans_read_exactly_the_owned_documents` lists
  them. The vocabulary, command and link scans pass over all of them. The two
  docstrings of Design 2 no longer say that only owned documents' headings
  are checked.
- **AC-4** [TCW-197 AC-6]. `tests/test_one_owner_per_fact.py` uses exactly
  the parameters of Design 3, with no limit on how many paragraphs may share a
  run, and passes over the real files with the allowed list of Design 3 and
  its reasons. Tests feeding it made-up text show it reporting: a skill
  paragraph copied from a guide paragraph; a skill paragraph copied from
  another skill file; a 30-word guide paragraph wrapped inside a 90-word skill
  paragraph; an allowed entry whose paragraphs were reworded below 0.8 (as
  stale); and an allowed entry whose phrase matches no paragraph. They show it
  not reporting two paragraphs inside one skill file, or a guide paragraph
  against a README paragraph. A mutation check is recorded in the implement
  round: with the measure changed to shared runs over all runs in either
  paragraph, the wrapped-copy test fails. Its run time over the real files is
  recorded in the implement round, and is under 5 seconds.
- **AC-5** [TCW-197 AC-7]. The five entries of Design 4 say what it says.
  `tests/test_repo_lifecycle.py` checks one phrase of each new clause and that
  each of the four entries of Design 4.1–4.4 names
  `docs/development/documentation.md`; a mutation check (one clause deleted,
  its check seen to fail) is recorded in the implement round. `tcw validate`
  passes, and `tcw work docs` prints the new wording.
- **AC-6** [the user's decision of 2026-12-11]. `tests/test_markdown_tables.py`
  applies the rule of Design 5 to every Markdown file outside `docs/work/` and
  passes today. Tests feeding it made-up text show it reporting a row placed
  after a paragraph inside a table, and not reporting a table that starts
  after a paragraph with no blank line before its header, a table inside a
  fenced block, or a row that follows another row. A test, or a check recorded
  in the implement round, shows it reporting lines 241 and 319, and no other
  line, of `skills/configure/references/work.md` as it stood at `67bbd3d6^`.
- **AC-7** [new]. `tcw/work/procedures/documentation-sync.md` no longer
  quotes the `Skill-Driven-Component` description, and still names that
  trigger as its example (Design 6). `tcw work procedure documentation-sync`
  prints the changed sentence.
- **AC-8** [TCW-197 AC-8]. No skill, guide or README text changes
  (`git diff main --stat -- skills docs/guide README.md` is empty), no
  Markdown file is added outside this item's folder, and
  `tests/test_exit_code_tables.py` and `tests/test_configuration_text_home.py`
  are unchanged. The whole suite passes when run as CI runs it (bare
  `pytest`).

### Coverage

The axes are the numbered parts of the Design: the rules document (D1), Guard
1's two changes (D2.1 heading check, D2.2 owned set), Guard 2 (D3), the
entries (D4), the split-table test (D5) and the procedure (D6).

| AC   | D1 rules | D2.1 heading check | D2.2 owned set | D3 near-copy | D4 entries | D5 split tables | D6 procedure |
| ---- | -------- | ------------------ | -------------- | ------------ | ---------- | --------------- | ------------ |
| AC-1 | review against TCW-197 Design 1 and 1a; `test_documentation_layout.py` | the links the section adds | n/a: `docs/development/` is not in the owned set (Design 2.2) | names the test (D1.7) | n/a: the entries are in `.tcw/tcw-config.yaml` | names the test (D1.7) | n/a: `tcw/` is not touched by D1 |
| AC-2 | n/a: tests made-up links | the new link tests and the mutation | n/a: D2.1 no longer reads `owned_paths()` | n/a | n/a | n/a | n/a |
| AC-3 | n/a | docstrings | `test_the_scans_read_exactly_the_owned_documents` and the three scans | n/a | n/a | n/a | n/a |
| AC-4 | n/a | n/a | n/a | the near-copy tests, the mutation, the timing | n/a | n/a | n/a |
| AC-5 | the entries name the rules document | n/a | n/a | n/a | `test_repo_lifecycle.py`, `tcw validate`, `tcw work docs` | n/a | n/a |
| AC-6 | n/a | n/a | n/a | n/a | n/a | the split-table tests and the `67bbd3d6^` check | n/a |
| AC-7 | n/a | n/a | n/a | n/a | the stale quote of the old entry | n/a | `tcw work procedure documentation-sync` |
| AC-8 | no skill, guide or README changes | the whole suite | the whole suite | the whole suite | the whole suite | the whole suite | the whole suite |

Each `n/a` means the criterion makes no claim about that part; the part it
names is checked by the criterion on its own row.

## Risks

- **R1. The near-copy test rejects a deliberate copy.** A later change may
  need the same paragraph in two skills, as the "Version check" one is. The
  failure message says how to add an allowed entry with its reason, and the
  rules document says so too, so the cost is one entry, written knowingly.
- **R2. A new pair lands near the threshold.** Scores move as text is edited;
  a pair at 0.79 today could reach 0.8 through an unrelated edit and fail
  someone else's change. Today no pair sits between 0.77 and 0.81. If it
  happens, the person whose edit raised the score either links instead of
  copying or adds an allowed entry; that is the guard working.
- **R3. Checking every heading makes renaming a heading cost more.** Renaming
  a heading in a skill, `CONTRIBUTING.md` or `docs/development/` now fails the
  suite until every link to it is updated, including links from old release
  notes and changelogs. This was already true for links into the guides, and
  is the purpose of the check. Links from `docs/work/` are not read.
- **R4. Collision with TCW-203.** Both items edit tests that TCW-195 wrote.
  This item does not edit `tests/test_documentation_layout.py`; it changes
  `link_problems` in `tests/test_docs_describe_3_0.py`, which TCW-203's items
  1, 2 and 4 do not touch. Whichever lands second sees any conflict at merge.
- **R5. The reworded entries are only words.** Nothing tests that an agent
  follows them. They steer whoever next edits a section; Guard 2 stops close
  copies whether or not the entries are read.

## Notes

### What changed since TCW-197's spec

- **Paths.** The lifecycle prompt files are at `.tcw/prompts/lifecycle/`
  (TCW-195); `owned_paths()` already names them there
  (`tests/test_docs_describe_3_0.py:66-67`). The use-cases document is at
  `docs/development/use-cases.md`.
- **Guard 1 is wider.** TCW-197 Design 5.1 widened `owned_paths()`, which
  also decided which headings are checked. TCW-195 since made the link check
  read every Markdown file, and TCW-203 asked for every target's headings to
  be checked. So the heading check no longer depends on `owned_paths()`
  (Design 2.1), and the widening of `owned_paths()` keeps only its other
  purpose, the scans (Design 2.2). The anchors TCW-197 counted (281 links)
  were links read from the owned documents; the 223 here are links with a
  `#` part outside `docs/work/`.
- **Guard 2's list, recomputed.** The same four pairs as TCW-197 found, at new
  lines: `configuration.md:320` is now `:418`, `multi-repo.md:178` is now
  `:197`, `taxonomy-and-capabilities.md:248` is now `:369`, and
  `skills/configure/references/work.md:277` is now `:281`. TCW-192's samples
  added no pair: samples are fenced code, which the test leaves out, and the
  sentences around them were not copied into a skill. TCW-200's new O7
  sentences add no pair over 0.8 (the closest, `skills/setup/references/project.md:133`
  against `skills/work/SKILL.md:148`, scores 0.74).
- **The documentation entries' lines.** TCW-195 added `CONTRIBUTING.md` and
  `docs/development/documentation.md` entries, so the four entries moved:
  `Jira-Change` from `:36-39` to `:48-52`, `Guide-Topic-Change` from `:40-48`
  to `:53-61`, `Skill-Driven-Component` from `:61-67` to `:81-87`,
  `Configuration-Key-Change` from `:68-72` to `:88-92`. The
  `Documentation-Layout-Change` entry is new, hence Design 4.6.
- **R6.** TCW-192 landed, so R6 names the marked samples (Design 1.1).
- **The split tables.** Both were repaired (TCW-196 and TCW-200), so the
  split-table test passes on arrival; TCW-197's plan offered it as an option,
  and the user added it to this item.
- **Not in TCW-197:** the procedure's quote of the old entry (Design 6) and
  the `Documentation-Layout-Change` entry (Design 4.6), both found by the
  repository-wide search this spec ran for the entry's wording and for
  documents that describe the rules document.

### TCW-203's item 3

Decided here (Design 2): this item checks the heading of every link into a
Markdown file, which is all of TCW-203's item 3. When this item completes, a
comment on TCW-203 says so, so that TCW-203 drops item 3 and keeps items 1, 2
and 4 and the padding. This spec does not edit TCW-203.

### How the measurements were run

On `main` at `10ae75dc`, 2026-12-11, with throwaway scripts outside the
repository: the near-copy scan of TCW-197's `resources/near_copy_scan.py` in
its overlap mode, with and without its limit of 50; the heading count and the
heading check over every Markdown file outside `docs/work/`, with
`link_problems`'s condition replaced as Design 2.1 says; the three scans over
the 47 files of Design 2.2; and the split-table rule over every Markdown file
git lists, and over `skills/configure/references/work.md` at `67bbd3d6^`.
