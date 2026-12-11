# Implement round 1

The work is on branch `impl-201` in the worktree
`.claude/worktrees/impl-201`, eight commits on top of `main` at `bb1a236d`.
Nothing is merged. The lead session decided the plan's four open questions
before this round started, and this round follows those decisions:

1. the split-table test reads every Markdown file outside `docs/work/`;
2. the one-sentence edit to `tcw/work/procedures/documentation-sync.md` is
   kept, with a changelog line and no release-notes entry;
3. no test reads git history: the `67bbd3d6^` check was run once by hand and
   is recorded below;
4. the fifth entry, `Documentation-Layout-Change`, is reworded.

This round answers no rejection; it is the first.

## What was done, by plan step

**1. Worktree.** Made at `.claude/worktrees/impl-201` on a new branch
`impl-201`, as the lead asked, rather than at `../TCW-201` on
`TCW-201-documentation-ownership-guards` as the plan says. It has its own
`.venv`; `import tcw` resolves to the worktree. Baseline, bare `pytest` with
`.venv/bin` first on `PATH`, before any change: **9170 passed, 115 skipped**
(22.5 minutes).

**2. Re-checking the starting point.** Each matches the spec:

- the near-copy scan of TCW-197's `resources/near_copy_scan.py` finds 1017
  paragraphs and 95 pairs at 0.8 or more: the 91 "Version check" pairs and
  the four pairs of spec Problem 3 at the same lines and scores (1.00, 0.84,
  0.83, 0.82). The next scores are 0.76, 0.75 and 0.74;
- `link_problems` had the condition
  `if not fragment or (target_rel != rel and target_rel not in owned):`, and
  `owned_paths()` left out `web-viewer.md`;
- the five documentation entries read as the spec quotes them.

**3. Every link's heading is checked** (commit `fb39e7ad`). The five tests of
the plan were added first. Before the change, two failed for the expected
reason (no heading problem reported: `assert [] == [... no heading with that
anchor]`): the link into another skill and the link into `CONTRIBUTING.md`.
The other three passed on their first run, because a guide was already in the
owned set and the "no such file" and non-Markdown paths already behaved. Then
the condition became
`if not fragment or (target_rel != rel and resolved.suffix != ".md"):`, the
unused `owned = owned_paths()` went, and the module docstring and the
docstring of `test_harness_points_at_where_a_subagent_is_never_required` were
corrected as the plan words them. `tests/test_docs_describe_3_0.py` and
`tests/test_documentation_layout.py` pass; the whole-repository check still
reports only its two `KNOWN_BROKEN` links.

**4. The wider owned set** (commit `483a7a48`). `owned_paths()` now globs
every `*.md` in `docs/guide/`, every `*.md` under `skills/` and every `*.md`
in `agents/`; the separate `skills/configure` lines went. It holds 47 files,
and `test_the_scans_read_exactly_the_owned_documents` lists them. The
vocabulary, command and link scans pass over all 47 (189 tests in the file
pass). Docstrings changed as the plan says.

**5. The split-table test** (commit `59625cd0`), `tests/test_markdown_tables.py`,
as the plan describes: `split_rows(text)`, `test_no_table_is_split` over
`markdown_files()` outside `docs/work/`, and five tests on made-up text, plus a
sixth that the first line is never reported. Run by hand (decision 3):
`split_rows` over `git show 67bbd3d6^:skills/configure/references/work.md`
returns exactly **`[241, 319]`**. Over today's files: nothing in the 601
outside `docs/work/`; inside it, only `TCW-107`'s plan line 459 and `TCW-116`'s
plan line 389, as the spec says.

**6. The near-copy test** (commit `7950bbd1`),
`tests/test_one_owner_per_fact.py`, with `THRESHOLD = 0.8`, `RUN = 5`,
`MIN_WORDS = 20`, no limit on how many paragraphs share a run, and the
allowed list of the plan (four entries by phrase, and the "Version check"
rule). Over the real files it finds the same 1017 paragraphs and the same 95
pairs as the script, every one allowed. Run time: the three real-file tests
take 0.04, 0.05 and 0.01 seconds (`--durations`); the whole file runs in
about 0.3 seconds, well under the 5 seconds of AC-4. No timing assertion is
in the suite.

**7. The ownership rules** (commit `437d3f88`). The opening paragraph of
`docs/development/documentation.md` gained the plan's sentence, and the new
section `## Who owns each kind of fact` follows `## Adding a row`, holding, in
order: why; the R1–R6 table (R3k and R3x included) with R6 worded as spec
Design 1.1 says; "R3 or R3x?"; the defaults rule with links to
`work.hooks.timeout` and `work.hooks.output-cap`; the "one sentence and a
link" rule; `### Which side owns each part of the configuration reference`
with all 17 rows of TCW-197 Design 1a, each section and guide heading written
as a link; `### Copies that already exist`; and `### The checks`. Every link
resolves, headings included: changing one anchor (`where-a-store-comes-from`
to `where-a-store-came-from`) made `test_documentation_layout.py` fail naming
that link, and it was restored. Checked row by row against TCW-197 spec
Design 1 and 1a: same rules, owners and "other side" text; R1's example
options and R3x's list are reworded in plain language without changing
their content.

**8. The documentation entries** (commit `dda22ba6`). The five entries were
reworded as the plan words them, each keeping its `path` and `trigger`.
`test_the_documentation_entries_send_editors_to_the_ownership_rules` was
written first and failed naming all 14 missing clauses; it passes after the
change. `.venv/bin/tcw validate`: `0 errors, 0 warnings, 0 unresolved`.
`.venv/bin/tcw work docs` prints the new wording of all five.

**9. The built-in procedure** (commit `6d66a981`).
`tcw/work/procedures/documentation-sync.md` now reads "TCW's own entries, for
example, define `[Skill-Driven-Component]`, for changes to what one of TCW's
skills must teach an agent — a trigger that doesn't fit the
`Public-{Name}-API` shape." `.venv/bin/tcw work procedure documentation-sync`
prints it; `tests/test_shipped_text.py` passes (216). The old wording remains
only in two configuration fixtures of old versions
(`tests/migrate/data/repo-tcw-config-3x.yaml`, `tests/fixtures/tcw-config-2.8.yaml`),
in `docs/development/history/`, and in work records, all of which record the
past and stay.

**10. Documentation sync** (commit `eec690ef`): below.

**11. Full suite and "nothing else changed".**

- Bare `pytest`, as CI runs it, after the last commit: **9282 passed, 115 skipped** (15.7 minutes), 112 more passing tests than the baseline.
- `git diff main --stat -- skills docs/guide README.md`: empty.
- `git diff main --name-status | grep '^A'`: only `tests/test_markdown_tables.py`,
  `tests/test_one_owner_per_fact.py` and the changelog entry. (This round file
  is in the primary checkout's item folder, uncommitted, as the lead asked.)
- `git diff main -- tests/test_exit_code_tables.py tests/test_configuration_text_home.py`:
  empty.
- `.venv/bin/tcw validate` from the worktree: `0 errors, 0 warnings, 0 unresolved`.

**12. TCW-203.** This item checks the heading of every link into a Markdown
file, which is all of TCW-203's item 3. The comment for TCW-203 is to be
posted by the session that completes this item, not here. Its text:

> Item 3 of this request (check `#heading` links into every Markdown file, not
> only a fixed set) was done by TCW-201: `link_problems` in
> tests/test_docs_describe_3_0.py now checks the heading of every link into a
> Markdown file. Items 1, 2 and 4 and the table padding remain.

## Mutation checks

Every test added here that passed on its first run was broken on purpose,
seen to fail, and restored. Each line gives the change and the tests that
failed, whose failure messages named the defect.

**`link_problems`** (`tests/test_docs_describe_3_0.py`):

- the condition put back to `target_rel not in owned_paths()` (the plan's
  check): the another-skill and `CONTRIBUTING.md` tests fail with
  `assert [] == [... no heading with that anchor]`;
- a missing file never reported: the two "no such file" tests fail;
- headings in other documents never checked: the four heading tests fail;
- headings checked in every kind of file: the non-Markdown test fails (it
  reports the `pyproject.toml` link);
- the `agents/` glob removed from `owned_paths()`: the pinned-set test fails
  naming `agents/backlog-auditor.md`.

**`tests/test_markdown_tables.py`:**

- nothing reported: the row-after-a-paragraph test fails (`[] == [5]`);
- no check of the line before: four tests fail, the real-files one among them;
- no separator check: the table-after-a-paragraph test fails (`[2] == []`);
- no fence tracking: both fence tests and the real-files test fail;
- the first line not exempt: the first-line test fails (`[1] == []`);
- a split table appended to `CONTRIBUTING.md`: `test_no_table_is_split` fails
  naming `CONTRIBUTING.md:88`.

**`tests/test_one_owner_per_fact.py`:**

- the score as shared runs over all runs in either paragraph (the plan's
  check): the wrapped-copy test fails (score 26 / 86 = 0.30, as the plan
  predicted), and so does the stale-entry test over the real files;
- every path counted as a guide: the copied-from-a-guide, copied-from-a-skill,
  wrapped-copy and version-check tests fail;
- paragraphs of one file compared: the one-file test fails;
- guide against README compared: the guide-and-README test fails, and the
  real-files test reports guide pairs;
- `MIN_WORDS` set to 19: the short-paragraph test fails;
- fences not skipped: the paragraph-splitting test and the real-files test fail;
- links not reduced to their text: the link-text test fails;
- entries allowing nothing: the allowed-pair test and the real-files test fail;
- the phrase check accepting any count: the matches-nothing and
  matches-two tests fail;
- staleness never reported: the reworded-entry test fails;
- the "Version check" rule applied to any file: the skill-files-only test fails;
- the rule turned off: the real-files test reports the 91 pairs, and the rule
  tests fail;
- the hook entry removed from `ALLOWED`: the real-files test fails naming
  `docs/guide/configuration.md:418 ~ skills/configure/references/work.md:281`;
- one phrase changed: the phrase test and the real-files test fail.

**`tests/test_repo_lifecycle.py`:**

- the appended clause deleted from `Jira-Change` (the plan's check): the new
  test fails naming `Jira-Change` and that clause;
- "its CLI surface" put back into `Skill-Driven-Component`: the absence
  assertion fails.

## Documentation entries

- `README.md` (Public-API): does not fire; nothing a user installs or runs
  changes.
- `CONTRIBUTING.md` (Contributor-Workflow-Change): fires; one paragraph added
  after the folder-map paragraph of "Running the tests", as the plan words it.
- `docs/development/documentation.md` (Documentation-Layout-Change): fires;
  step 7 is the change. No Markdown file was added, so the folder map is
  unchanged.
- `docs/guide/jira.md` (Jira-Change) and `docs/guide/<topic>.md`
  (Guide-Topic-Change): do not fire; no guide changes (AC-8). Their entries'
  wording changed in step 8.
- `docs/release-notes/upcoming/<folder>.md` (Public-API): no entry, by the
  lead's decision 2: nothing a user does or sees changes.
- `docs/changelogs/upcoming/<folder>.md` (Any-Code-Change): fires; written as
  `docs/changelogs/upcoming/TCW-201-write-down-who-owns-each-kind-of-documentation-fact-and-add-tests-that-refuse-new-copies.md`,
  with `## Changed` (the procedure sentence) and `## Internal` (the rest).
- `examples/<setup>/README.md` (Public-API): does not fire.
- `skills/<component>/SKILL.md` (Skill-Driven-Component): does not fire; no
  component's behavior changes (AC-8).
- `skills/configure/references/<document>.md` (Configuration-Key-Change): does
  not fire; no key changes.
- `docs/development/use-cases.md` (Project-Setup-Change): does not fire.

## Records changed

None. `capabilities.yaml` declares nothing, as the spec says; no taxonomy or
capability record changes.

## What the plan or spec got wrong

- **The worktree's place and branch name** (plan step 1): the lead asked for
  `.claude/worktrees/impl-201` on branch `impl-201`. Nothing else depends on
  the name.
- **The near-copy test needs more than the plan's three real-file tests'
  functions.** The plan names `near_copies`; the allowed list also needed
  `paragraphs`, `phrase_problems`, `stale_entries`, `is_allowed` and
  `version_check_skills`, so the failure tests could feed them made-up text.
  The "Version check" staleness ("fewer than two skills have the paragraph")
  is a separate function and a separate assertion in
  `test_every_allowed_pair_is_still_a_close_copy`, because folding it into
  `stale_entries` made every made-up test that had no "Version check"
  paragraph report the rule as stale.
- **Fences.** The script recognizes only backtick fences; the test also skips
  `~~~` fences, as the split-table test does. It finds the same 1017
  paragraphs and 95 pairs either way.
- **Extra tests** beyond the plan's lists: the first line of a document is
  never reported (split tables); and for the near-copy test, how a document
  is split into paragraphs, that a link counts as its text, that an allowed
  pair is not reported, that a phrase matching two paragraphs is reported,
  and that the "Version check" rule covers `SKILL.md` files only.
- **The rules section has a heading the plan does not name**:
  `### Copies that already exist`, for the plan's step 7.5 paragraph, so it
  does not read as part of the configuration-reference table's section.
- **A process slip, not a plan error:** about a minute after the baseline
  suite started, `tests/test_docs_describe_3_0.py` was edited in the worktree,
  then reverted before any other test read it. The suite had already
  imported that module, and the baseline passed; the edit was reapplied after
  the baseline finished.

Nothing in the spec was found wrong: every line, count and score it cites
matched the worktree when checked.
