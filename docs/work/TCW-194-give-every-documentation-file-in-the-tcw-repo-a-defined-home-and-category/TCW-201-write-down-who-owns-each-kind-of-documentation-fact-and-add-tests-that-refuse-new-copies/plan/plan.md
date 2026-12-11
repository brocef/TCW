# Plan — Write down who owns each kind of documentation fact, and add tests that refuse new copies

Follows this item's spec, which follows TCW-197's plan, "Child 2 — the rules
and the guards" (steps 2.1–2.12). Line numbers are those of `main` at
`10ae75dc` (2026-12-11). Each step also names the text it changes, so it still
finds its place if lines move; step 2 checks that before anything is edited.

Every step leaves the whole suite passing. The order puts the test changes
first, so that each later text change (the rules section, the entries, the
procedure) is checked by the guards as it lands:

| Step | What | Spec |
| ---- | ---- | ---- |
| 1 | Worktree and virtual environment | — |
| 2 | Re-check the starting point | — |
| 3 | Guard 1, part 1: the heading of every link into a Markdown file | Design 2.1, AC-2 |
| 4 | Guard 1, part 2: the wider owned set | Design 2.2, AC-3 |
| 5 | The split-table test | Design 5, AC-6 |
| 6 | Guard 2: the near-copy test | Design 3, AC-4 |
| 7 | The ownership rules in the rules document | Design 1, AC-1 |
| 8 | Guard 3: the documentation entries | Design 4, AC-5 |
| 9 | The built-in procedure's example | Design 6, AC-7 |
| 10 | Documentation Sync | — |
| 11 | Full suite and the "nothing else changed" checks | AC-8 |
| 12 | The note for TCW-203 | Notes, "TCW-203's item 3" |

## Steps

**1. Make the worktree.** From the primary checkout:

```sh
git -C /Users/brian/Projects/TCW pull --ff-only
git -C /Users/brian/Projects/TCW worktree add ../TCW-201 -b TCW-201-documentation-ownership-guards
```

Then, with the current directory at the worktree's root, give it its own
virtual environment, as `AGENTS.md`, "Working in a git worktree", says:
`python -m venv .venv` and `.venv/bin/pip install -e '.[dev]'`. Run every
later command from the worktree's root with `.venv/bin/pytest` and
`.venv/bin/tcw`. Step 9 edits a file under `tcw/`; because it is edited in the
worktree, the `tcw` the primary checkout uses to drive the lifecycle is not
affected. Done when `.venv/bin/python -c "import tcw; print(tcw.__file__)"`
prints a path inside the worktree and `.venv/bin/pytest -q` passes.

**2. Re-check the starting point.** Other items edit the same files
(TCW-203 edits `tests/test_documentation_layout.py`; anything may edit the
guides and skills). Before editing:

- run the near-copy scan, `python
  docs/work/TCW-197-give-each-fact-in-the-guides-and-skills-one-owner-and-remove-the-copies/resources/near_copy_scan.py
  . 5 20 0.7 containment`, and confirm the pairs at or above 0.8 are still
  the "Version check" pairs and the four of spec Problem 3. If a pair was
  added or removed, the allowed list of step 6 follows what the scan shows,
  and the implement round says why;
- confirm `link_problems` still has the condition
  `if not fragment or (target_rel != rel and target_rel not in owned):` and
  `owned_paths()` still has the `web-viewer.md` exclusion
  (`tests/test_docs_describe_3_0.py:236`, `:68-69`);
- confirm the five documentation entries still read as quoted in spec
  Problem 4 (`.tcw/tcw-config.yaml:42-92`).

Done when each check is recorded in the implement round, as "as the spec
says" or with what differs.

**3. Guard 1, part 1: check the heading of every link into a Markdown file
(AC-2).** In `tests/test_docs_describe_3_0.py`:

- In `link_problems` (`:215-241`), drop `owned = owned_paths()` and change the
  condition at `:236` to skip the heading check unless the target is this
  document or a file whose name ends in `.md`:
  `if not fragment or (target_rel != rel and resolved.suffix != ".md"):`.
  The comment above it (`:235`) becomes: "A link's heading is checked when it
  points into this document or into any Markdown file."
- Add, beside `test_the_link_check_reports_a_missing_heading` (`:255-259`):
  - `test_the_link_check_reports_a_skill_link_to_a_missing_guide_file`:
    `link_problems("skills/work/SKILL.md", "See [x](../../docs/guide/nowhere.md).")`
    returns exactly `["skills/work/SKILL.md:1: ../../docs/guide/nowhere.md: no such file"]`;
  - `test_the_link_check_reports_a_skill_link_to_a_missing_guide_heading`:
    the same document linking `../../docs/guide/multi-repo.md#no-such-heading`
    returns its "no heading with that anchor" line;
  - `test_the_link_check_reports_a_missing_heading_in_another_skill`:
    linking `../taxonomy/SKILL.md#no-such-heading` from
    `skills/work/SKILL.md`;
  - `test_the_link_check_reports_a_missing_heading_in_contributing`: linking
    `../../CONTRIBUTING.md#no-such-heading` from `docs/guide/x.md`;
  - `test_the_link_check_ignores_the_fragment_of_a_link_to_a_file_that_is_not_markdown`:
    linking `../../pyproject.toml#no-such-heading` from `docs/guide/x.md`
    returns nothing.
- Correct two texts: the module docstring's line "an `#anchor` into an owned
  document at a heading in it" (`:14`) becomes "and an `#anchor` into any
  Markdown file at a heading in it"; in the docstring of
  `test_harness_points_at_where_a_subagent_is_never_required` (`:361-364`),
  replace "The link check above reads anchors only in owned documents, and the
  work skill is not one, so the anchor is checked here." with "The link check
  above checks that the anchor exists; this test checks that the section it
  names says what the sentence claims."

Mutation check: put the condition back to the `owned_paths()` one, run the
new tests, and confirm the `CONTRIBUTING.md` and other-skill tests fail
because no heading problem is reported (not for another reason); restore.
Done when `.venv/bin/pytest -q tests/test_docs_describe_3_0.py
tests/test_documentation_layout.py` passes (the whole-repository check still
reports only its two `KNOWN_BROKEN` links) and the mutation is recorded in the
implement round.

**4. Guard 1, part 2: widen `owned_paths()` (AC-3).** In the same file:

- In `owned_paths()` (`:62-72`), replace the `docs/guide` glob that excludes
  `web-viewer.md` with one that keeps every `*.md` in `docs/guide/`, and add
  every `*.md` under `skills/` at any depth (`rglob`) and every `*.md` in
  `agents/`. The existing `skills/configure/SKILL.md` and
  `skills/configure/references` entries are then covered by the `skills/`
  glob and are removed as separate lines. Its docstring becomes: "Every
  document the vocabulary, link and command scans read, by glob."
- In `test_the_scans_read_exactly_the_owned_documents` (`:80-102`), write out
  the 47 paths: the 20 there today, plus `agents/backlog-auditor.md`,
  `agents/reviewer.md`, `docs/guide/web-viewer.md`, `skills/README.md`, every
  `skills/*/SKILL.md` not already listed (13 files), and
  `skills/documentation-sync/references/cut-version.md`,
  `skills/documentation-sync/references/release-notes-and-changelogs.md`,
  `skills/setup/references/{capabilities,install,jira,project,taxonomy}.md`,
  `skills/work-create/references/find-overlap.md`,
  `skills/work/references/commands.md` and `skills/work/references/tags.md`.
- The module docstring's paragraph naming the owned documents (`:6-9`)
  becomes: "the README, every guide, every Markdown file under `skills/` and
  `agents/`, the three lifecycle documents, and the section of `AGENTS.md`
  headed …".

Done when `.venv/bin/pytest -q tests/test_docs_describe_3_0.py` passes, which
runs the vocabulary, command and link scans over all 47 files (on 2026-12-11
they found no problem).

**5. The split-table test (AC-6).** Create `tests/test_markdown_tables.py`:

- A module docstring saying what it checks and why (the D4 problem of
  TCW-197's spec: a paragraph in the middle of a table cuts the rows after it
  off; the user's decision of 2026-12-11), and that `docs/work/` is not read
  because its documents are records of past work.
- `split_rows(text: str) -> list[int]`: the 1-based line numbers the rule of
  spec Design 5 reports. Track fences: a line whose stripped form starts with
  three backticks or three tildes opens a fence, and the next line starting
  with the same three characters closes it; lines inside are skipped. A line
  is reported when it starts, after spaces, with `|`; the line before is not
  blank and does not start, after spaces, with `|`; and the line after is not
  a separator row, which is a non-blank line made only of `|`, `-`, `:` and
  spaces with at least one `-`. The first line of a document is never
  reported.
- `test_no_table_is_split`: for every path in
  `tests.test_documentation_layout.markdown_files()` not starting with
  `docs/work/`, no line is reported; the failure lists `path:line` for each,
  and says to move the paragraph after the table or put a blank line and a
  new header before the rows.
- Tests on made-up text: a row after a paragraph inside a table is reported
  (`"| a | b |\n| - | - |\n| 1 | 2 |\nA paragraph.\n| 3 | 4 |\n"` → `[5]`); a
  table whose header follows a paragraph with no blank line is not reported;
  rows inside a ```` ``` ```` fence and inside a `~~~` fence are not reported;
  a row after a row is not reported.
- No test reads git history: CI checks out with `actions/checkout`'s default
  depth of 1 (`.github/workflows/test.yml:68`), so commit `67bbd3d6^` is not
  there. Instead, run once by hand and record the output in the implement
  round: `split_rows` over the text of `git show
  67bbd3d6^:skills/configure/references/work.md` returns exactly
  `[241, 319]`, the two tables TCW-196 and TCW-200 repaired.

Done when `.venv/bin/pytest -q tests/test_markdown_tables.py` passes and
the recorded `67bbd3d6^` result is `[241, 319]`.

**6. Guard 2: the near-copy test (AC-4).** Create
`tests/test_one_owner_per_fact.py` from
`docs/work/TCW-197-…/resources/near_copy_scan.py`, with the parameters of
spec Design 3, items 1–8, and these differences from the script:

- no limit on how many paragraphs may share a run (the script's
  `if len(ids) > 50: continue` is left out);
- paragraphs keep their file and first line, so a failure can name them;
- a `near_copies(texts: dict[str, str]) -> list[Pair]` function, where a
  path's kind is "skill" when it starts with `skills/` and "guide" otherwise,
  returning each pair at or over 0.8 with both paths, both first lines and
  the score;
- a module constant `THRESHOLD = 0.8`, `RUN = 5`, `MIN_WORDS = 20`.

**The allowed list**, a module constant of entries `(file_a, phrase_a,
file_b, phrase_b, reason)`, phrases written in normalized form (lowercase
words separated by single spaces), plus the "Version check" rule. Each phrase
below was checked on 2026-12-11 to match exactly one paragraph in its file:

| Files | Phrase | Reason |
| --- | --- | --- |
| `skills/configure/references/work.md`, `docs/guide/configuration.md` | `a hook is a command binding in a pre or post list` | not yet swept: removed when its section is next edited |
| `skills/capabilities/SKILL.md`, `skills/taxonomy/SKILL.md` | `can also be created and edited through the local tcw serve web app` | the same |
| `skills/configure/references/projects.md`, `docs/guide/multi-repo.md` | `tcw manifest local yaml personal to this machine and never` | the same |
| `skills/configure/references/stores.md`, `docs/guide/taxonomy-and-capabilities.md` | `state file tcw taxonomy yaml or tcw capability yaml beside the record s description md` | the same |
| any two `skills/*/SKILL.md` | a paragraph whose normalized text starts with `version check` | each skill must stand alone in every harness (`.tcw/prompts/lifecycle/harness.md`), so the copy is deliberate |

Tests over the real files (each reads every `*.md` under `skills/`, every
`*.md` in `docs/guide/`, and `README.md`):

- `test_no_skill_repeats_another_document`: every reported pair is allowed;
  the failure names both files and lines and the score, and says: link to
  the fact's owner (`docs/development/documentation.md`, "Who owns each kind
  of fact") or, for a deliberate copy, add an allowed entry with its reason;
- `test_every_allowed_phrase_matches_one_paragraph`: each phrase matches
  exactly one paragraph in its file; names the entry when not;
- `test_every_allowed_pair_is_still_a_close_copy`: each entry's two
  paragraphs are a reported pair; when not, names the entry and says to
  delete it; and at least two `SKILL.md` files have a "Version check"
  paragraph.

Tests on made-up text, fed to `near_copies` (and to the allowed-list
functions where named):

- a 40-word paragraph in `skills/a/SKILL.md` copied word for word into
  `docs/guide/a.md` is reported;
- the same copied into `skills/b/SKILL.md` is reported;
- a 30-word guide paragraph wrapped inside a 90-word skill paragraph (30
  words of other text before and after it) is reported;
- the same paragraph twice inside one skill file is not reported;
- the same paragraph in `docs/guide/a.md` and `README.md` is not reported;
- a paragraph of 19 words copied between a skill and a guide is not reported;
- an allowed entry whose skill paragraph has been reworded so the pair scores
  below 0.8 is reported as stale;
- an allowed entry whose phrase matches no paragraph is reported.

Mutation check: change the score to shared runs divided by all runs in either
paragraph, and confirm the wrapped-copy test fails because the score falls
below 0.8 (the 26 runs of the 30-word paragraph are all shared, out of 86
runs in the two together: about 0.30); restore. Then time it:
`.venv/bin/pytest tests/test_one_owner_per_fact.py --durations=0`. No timing
assertion goes in the suite. Done when the file passes over the real files,
the mutation and the time (under 5 seconds) are recorded in the implement
round.

**7. Write the ownership rules (AC-1).** In
`docs/development/documentation.md`:

- In the opening paragraph (`:3-7`), after "and how to decide for a new one.",
  add: "It also says which document owns each kind of fact, so that a fact is
  written once and linked from everywhere else ([Who owns each kind of
  fact](#who-owns-each-kind-of-fact))."
- Add `## Who owns each kind of fact` at the end of the file, after
  `## Adding a row`. It holds, in plain language and in this order:
  1. One paragraph on why: the guides are for people, the skills for agents,
     and the configuration reference for both; a fact written in two places
     drifts (TCW-197 found three that had).
  2. The rules table, R1, R2, R3, R3k, R3x, R4, R5, R6, with the columns
     "Kind of fact", "Owner" and "Any other place holds", from TCW-197 spec
     Design 1. R6's owner reads: the example projects under `examples/`; a
     guide or the README shows a sample only as a block run in one of them
     and marked `<!-- tcw-example: <folder> -->`, as
     [`examples/README.md`](../../examples/README.md#samples-in-the-guides)
     explains. Write the marker in backticks so it is not an HTML comment in
     the rendered page.
  3. The test for R3 against R3x, the defaults rule (with the
     `work.hooks.timeout` and `work.hooks.output-cap` example, linking each to
     its heading in `skills/configure/references/work.md`), and the "one
     sentence and a link" rule, each as in TCW-197 spec Design 1.
  4. `### Which side owns each part of the configuration reference`: the
     table of TCW-197 spec Design 1a, rows naming sections by heading and
     linked, with the guide's side linked to its heading:

     | Reference section | Owner | The other side keeps |
     | --- | --- | --- |
     | `work.md`, "The format line and key names" | the reference (R3k) | `configuration.md`, "Every file says its format: `tcw-version`": why the line exists, and a link |
     | `work.md`, "What a parent passes down" | the reference (R3x) | `multi-repo.md`, "Parents and children", and `configuration.md`, "What a project takes from its parents": the concept, and a link |
     | `work.md`, "Binding kinds", "Conditions: `when:`", "Keeping the layer below: `inherit: true`" | the reference (R3x) | `configuration.md`, "Stages and their bindings": an example and the concept, and a link |
     | `work.md`, "How hooks run", "What a `generate:` binding gets", "The request in a prompt", "Hook limits" | the reference (R3x) | `configuration.md`, "How hooks run": one paragraph on what hooks are for, and a link |
     | `work.md`, "Procedures" | the reference (R3k) | `configuration.md`: the concept |
     | `jira.md`, "Stages and statuses" | the reference (R3x) | `docs/guide/jira.md`, "Stages and statuses": the concept, and a link |
     | `jira.md`, "Checking the configuration against Jira" | the guide (R3), `docs/guide/jira.md`, "Checking the workflow" | the reference: "run `tcw validate --remote` after editing" (R4), and a link |
     | `personal.md`, "The layers, in order", "How the layers merge" | the guide (R3), `configuration.md`, "Layers: the project's file and your own" | the reference: one sentence and a link |
     | `personal.md`, "Turning personal configuration off: `TCW_NO_PERSONAL_CONFIG`", "Override variables" | the reference (R3x) | the guide: a link |
     | `personal.md`, "Who may set each key" | the reference (R3k) | — |
     | `personal.md`, "Seeing the result" | the skill (R4) | — |
     | `projects.md`, "Where a related project is: the manifests" | split: the entry keys and their error text are the reference's (R3k); the order TCW searches is the guide's, `multi-repo.md`, "How TCW looks for a project" (R3) | each links to the other |
     | `projects.md`, "Fetching a related project" | the guide (R3), `multi-repo.md`, "Where a clone may be placed" | the reference: one sentence and a link |
     | `projects.md`, "A project moved over from 3.x" | the guide (R3), `multi-repo.md`, "Moving from 3.x", and the 3.x-to-4.0 upgrade guide | one sentence and a link |
     | `stores.md`, "A different folder", "Where a store comes from" | the reference (R3x) | `multi-repo.md`, "Stores in another repository": the concept, and a link |
     | `stores.md`, "What a project inherits is not a store key" | the guide (R3) | one sentence and a link |
     | `docs-sync.md`, "Two forms — prefer config in a TCW project", "Setting the entries up with the user", "Common Mistakes" | the skill (R4) | — |

     Write each named heading as a link to it (relative to
     `docs/development/`, so `../../skills/configure/references/work.md#binding-kinds`
     and `../guide/configuration.md#stages-and-their-bindings`); step 3's
     check then fails on any that does not resolve.
  5. One paragraph: the copies that exist today are not failures; each is
     brought into line, by the rules above, the next time its section is
     edited for another reason, and the documentation entries in
     `.tcw/tcw-config.yaml` send whoever edits a guide, a skill or the
     reference here.
  6. `### The checks`: `tests/test_one_owner_per_fact.py` fails when a skill
     paragraph repeats most of the wording of a guide, README or other skill
     paragraph (it catches close wording only; a reworded copy is for
     review), and how to add an allowed entry for a deliberate copy, with a
     reason; `tests/test_markdown_tables.py` fails when a paragraph splits a
     table; and the link check fails on a link to a heading that does not
     exist, in any Markdown file.
- Do not put anything under `## The folder map`, and add no row: no Markdown
  file is added.

Done when `.venv/bin/pytest -q tests/test_documentation_layout.py
tests/test_docs_describe_3_0.py tests/test_markdown_tables.py` passes (every
link the section adds resolves, headings included, and its tables are whole),
and the section's text is checked against TCW-197 spec Design 1 and 1a, row by
row, in the implement round.

**8. Guard 3: the documentation entries (AC-5).** In `.tcw/tcw-config.yaml`,
keep every entry's `path` and `trigger`. Write each description as a plain
scalar without the two characters colon-space (YAML would end the scalar
there); where a colon is wanted, use parentheses or a dash instead.

- `Skill-Driven-Component` (`:81-87`), replace the description with: "The
  driving skills (`work`, `capabilities`, …) that teach agents to operate each
  component through its CLI. Update the matching skill when what an agent must
  do with the component changes (when to act, what to decide or ask, and in
  what order). For what a command, option or key is, link to its `--help`, a
  guide or the configuration reference rather than restating it. The
  ownership rules are in docs/development/documentation.md ("Who owns each
  kind of fact"); a section that already holds a copy is brought into line
  when it is edited. How to configure a component goes to `configure`, not to
  the component's skill."
- `Guide-Topic-Change` (`:53-61`) and `Jira-Change` (`:48-52`): append "Link
  to the configuration reference for a key's exact rules, its default and the
  behavior it controls, rather than restating them. The ownership rules are
  in docs/development/documentation.md ("Who owns each kind of fact"); a
  section that already holds a copy is brought into line when it is edited."
  Keep the sentence naming `Jira-Change` in `Guide-Topic-Change`, which
  `tests/test_repo_lifecycle.py:141-142` checks.
- `Configuration-Key-Change` (`:88-92`): append "Link to the topic guide for a
  concept rather than restating it." and the same ownership-rules sentence.
- `Documentation-Layout-Change` (`:42-47`): replace with "Where each kind of
  Markdown file in this repository goes, the folder map
  tests/test_documentation_layout.py checks every Markdown file against, and
  which document owns each kind of documentation fact. Update when a Markdown
  file is added where no row of the folder map matches, when a folder's
  purpose changes, or when who owns a kind of fact changes."

In `tests/test_repo_lifecycle.py`, add
`test_the_documentation_entries_send_editors_to_the_ownership_rules`, beside
`test_the_documentation_entries_are_those_of_design_6_4` (`:135-142`). It
reads each entry's description with whitespace collapsed and asserts:
`Skill-Driven-Component` contains "when what an agent must do with the
component changes" and "rather than restating it", and no longer contains
"its CLI surface"; `Guide-Topic-Change` and `Jira-Change` contain "for a key's
exact rules, its default and the behavior it controls";
`Configuration-Key-Change` contains "for a concept rather than restating it";
`Documentation-Layout-Change` contains "owns each kind of documentation fact";
and each of the first four contains "docs/development/documentation.md" and
"brought into line when it is edited".

Mutation check: delete the appended clause from `Jira-Change`, confirm the
test fails naming it; restore. Done when `.venv/bin/pytest -q
tests/test_repo_lifecycle.py` passes, `.venv/bin/tcw validate` passes, and
`.venv/bin/tcw work docs` prints the new wording (recorded in the implement
round).

**9. The built-in procedure's example (AC-7).** In
`tcw/work/procedures/documentation-sync.md:14`, replace "TCW's own entries,
for example, define `[Skill-Driven-Component]` — "always update the matching
driving skill (`work`, `capabilities`, …) whenever the component it drives
changes: its CLI surface, model/fields, lifecycle, or guardrails" — a
trigger that doesn't fit the `Public-{Name}-API` shape." with "TCW's own
entries, for example, define `[Skill-Driven-Component]`, for changes to what
one of TCW's skills must teach an agent — a trigger that doesn't fit the
`Public-{Name}-API` shape." Leave the rest of the paragraph and file
unchanged. Done when `.venv/bin/tcw work procedure documentation-sync` prints
the new sentence and `.venv/bin/pytest -q tests/test_shipped_text.py`
passes.

**10. Documentation Sync** — see the block below.

**11. Full suite and the "nothing else changed" checks (AC-8).** Run
`.venv/bin/pytest` (bare, as CI runs it). Then:

- `git diff main --stat -- skills docs/guide README.md` prints nothing;
- `git diff main --name-status | grep '^A'` lists only
  `tests/test_one_owner_per_fact.py`, `tests/test_markdown_tables.py`, the
  changelog entry of step 10 and files in this item's folder;
- `git diff main -- tests/test_exit_code_tables.py
  tests/test_configuration_text_home.py` prints nothing.

Done when all pass and are recorded in the implement round. Merge to `main`
only after completion, or on the user's request.

**12. The note for TCW-203.** In the implement round, say that this item
checks the heading of every link into a Markdown file, which is all of
TCW-203's item 3. When this item completes, the completing session posts on
TCW-203 (`tcw work comment TCW-203`, text on standard input): "Item 3 of this
request (check `#heading` links into every Markdown file, not only a fixed
set) was done by TCW-201: `link_problems` in tests/test_docs_describe_3_0.py
now checks the heading of every link into a Markdown file. Items 1, 2 and 4
and the table padding remain." Done when the round names it; the comment
itself is posted at completion, not by the implementer.

## Documentation Sync

Evaluated against every entry `tcw work docs` prints:

- `README.md` (Public-API): does not fire; no installation or part of TCW
  changes.
- `CONTRIBUTING.md` (Contributor-Workflow-Change): **fires**, because the
  suite gains checks a contributor will meet. In "Running the tests", after
  the paragraph that begins "Every Markdown file must have a place in the
  folder map" (`CONTRIBUTING.md:44-49`), add one paragraph: "Three checks
  keep each fact in one place: the suite fails when a skill repeats most of
  the wording of a guide, the README or another skill, when a link points at
  a heading that does not exist, and when a paragraph splits a table. Which
  document owns each kind of fact, and what to do when a copy is
  deliberate, is in
  [`docs/development/documentation.md`](docs/development/documentation.md#who-owns-each-kind-of-fact)."
- `docs/development/documentation.md` (Documentation-Layout-Change): step 7
  is the change; no folder's purpose changes and no Markdown file is added,
  so the folder map is unchanged. The entry's own description changes in
  step 8.
- `docs/guide/jira.md` (Jira-Change) and `docs/guide/<topic>.md`
  (Guide-Topic-Change): do not fire; no guide changes (AC-8). Their entries'
  wording changes in step 8.
- `docs/release-notes/upcoming/` (Public-API): no entry. Nothing a user does
  or sees changes; the procedure's example sentence (step 9) describes TCW's
  own entries and changes no rule.
- `docs/changelogs/upcoming/TCW-201-write-down-who-owns-each-kind-of-documentation-fact-and-add-tests-that-refuse-new-copies.md`
  (Any-Code-Change): **write it**, with `## Changed`: the built-in
  documentation-sync procedure no longer quotes TCW's own
  `Skill-Driven-Component` entry; and `## Internal`: `link_problems` checks
  the heading of every link into a Markdown file; the vocabulary, command and
  link scans read every guide and every Markdown file under `skills/` and
  `agents/`; new `tests/test_one_owner_per_fact.py` (near-copy check, with its
  allowed list) and `tests/test_markdown_tables.py` (split tables); the
  ownership rules in `docs/development/documentation.md`; and the reworded
  `Skill-Driven-Component`, `Guide-Topic-Change`, `Jira-Change`,
  `Configuration-Key-Change` and `Documentation-Layout-Change` entries.
- `examples/<setup>/README.md` (Public-API): does not fire; no command or
  behavior changes.
- `skills/<component>/SKILL.md` (Skill-Driven-Component): does not fire; no
  component's behavior changes, and no skill text changes (AC-8).
- `skills/configure/references/<document>.md` (Configuration-Key-Change):
  does not fire; no key changes.
- `docs/development/use-cases.md` (Project-Setup-Change): does not fire; no
  setup behaves differently.

## Verification

What the tests cannot check, and how each is checked instead:

- **That the rules section says what TCW-197 decided (AC-1).** No test
  compares prose with prose. The reviewer reads the section against TCW-197
  spec Design 1 and 1a, row by row, and against R6's wording in this spec's
  Design 1.1.
- **That the reworded entries read well to an agent.** `tcw work docs`
  output is read once at review; the phrase checks of step 8 only prove the
  clauses are there.
- **That the tables in the new section render.** The split-table test checks
  that no paragraph splits them; QA opens the document on GitHub after merge
  and sees both tables whole and the links opening the right headings (QA
  plan, scenario 3).
- **The run time of the near-copy test** is measured once (step 6), not
  asserted.
- **The TCW-203 hand-over** is a comment posted at completion (step 12);
  nothing checks that TCW-203 then drops its item 3.

## Self-review against the acceptance criteria

| AC | Covered by |
| -- | ---------- |
| AC-1 | 7 (and 3, which checks its links' headings) |
| AC-2 | 3 |
| AC-3 | 4 |
| AC-4 | 6 |
| AC-5 | 8 |
| AC-6 | 5 |
| AC-7 | 9 |
| AC-8 | 11 |

Every step traces to one of these, except 1 (the worktree, required by the
implement stage), 2 (re-checking what other items may have moved), 10
(Documentation Sync) and 12 (the hand-over to TCW-203 that the spec's Notes
decided). No blocker needs recording: TCW-195 (this item's blocker) is
completed, and TCW-200, which the split-table test needed to land first, is
completed too.
