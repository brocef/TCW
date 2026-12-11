# Plan — Use real output from the example projects in the README and guides

Implements the spec beside this file. Sample IDs (R2, C1, T9, …) are the rows
of the spec's Design 2; "rule N" is Design 1, rule N; criteria are the
spec's acceptance criteria.

**Where things are written.**

- Code and documentation changes: on branch `impl-192`, in the worktree
  `/Users/brian/Projects/TCW/.claude/worktrees/impl-192`.
- This item's own documents (implement and review rounds, handoffs): in the
  **primary checkout**, `/Users/brian/Projects/TCW`, at the path
  `tcw work path TCW-192 implement --next` prints when run there, because
  `tcw` reads rounds from there. They are not committed on the branch.
- This item changes no file under `tcw/`, so the `tcw` CLI may be used for
  the lifecycle as usual (the `AGENTS.md` exception does not apply). Only
  the lead moves the item, with `tcw work advance` from the primary
  checkout.
- In every Bash call that runs `tcw` for this repository's own work items,
  first `source ~/.bashrc >/dev/null 2>&1` (the Jira credentials).
- Use absolute paths; do not combine `cd <dir> && <cmd>` with output
  redirection. Use `git -C <folder>`.

**TCW-195 runs at the same time** on branch `impl-195` (decided by the
lead, 2026-12-11). It moves `docs/lifecycle/*`, `docs/use-cases.md`,
`docs/releasing.md`, the upgrade guides and
`docs/guide/examples/commit-item-after-move.sh`, restructures `README.md`,
and adds a folder map with a test; it leaves sample blocks' content alone.
This plan works against `main` as it is when Step 0 runs; the merge
section says how the second of the two to merge reconciles them.

**The repository is public.** Every name written is made up and generic;
no folder of the machine doing the work, and no real person's name, is
written into any file (criterion 9). Commit messages carry no co-author or
session lines.

## Step 0 — Prepare the worktree

1. `git -C /Users/brian/Projects/TCW pull --ff-only`.
2. `git -C /Users/brian/Projects/TCW worktree add .claude/worktrees/impl-192 -b impl-192 main`.
3. From the worktree's root (`cd /Users/brian/Projects/TCW/.claude/worktrees/impl-192`,
   no redirection on that line): `python -m venv .venv`, then
   `.venv/bin/pip install -e '.[dev]'` (`AGENTS.md`, "Working in a git
   worktree").
4. Check the worktree's `tcw` is the one that runs: from a folder outside
   the worktree, `/Users/brian/Projects/TCW/.claude/worktrees/impl-192/.venv/bin/python -c "import tcw; print(tcw.__file__)"`
   prints a path inside the worktree. If it prints the primary checkout's
   path, stop and report: captured output would come from the wrong code.
5. Baseline: `.venv/bin/pytest -q` from the worktree root passes. Record
   `git -C <worktree> rev-parse HEAD` in the first implement round.

**Done when:** the four checks above hold.

## Step 1 — Commands after `$ ` stay checked (spec Design 4)

File: `tests/test_documented_cli_surface.py`.

1. In `_invocations` (`:115-129`), for each fenced block:
   - if any line of the block, after leading spaces, starts with `$ `,
     read only those lines, drop the `$ ` and the trailing comment, and
     keep the rest when it starts with `tcw `;
   - otherwise read lines starting `tcw ` as today.
2. Add cases to `test_only_real_invocations_are_parsed`:
   - ``"```console\n$ tcw work list --all\nbookshelf.work/x\n```\n"`` gives
     `["tcw work list --all"]`;
   - ``"```console\n$ tcw work tags rm bug\ntcw work tags rm: tag 'bug' is inherited\n```\n"``
     gives `["tcw work tags rm bug"]` (the output line is not read);
   - ``"```sh\ntcw work list\n```\n"`` still gives `["tcw work list"]`.
3. Run `.venv/bin/pytest tests/test_documented_cli_surface.py tests/test_docs_describe_3_0.py -q`.
   `docs/guide/cli.md:406` (`$ tcw work new 'A part' --parent ...`) is now
   checked and must pass.
4. Mutation check (criterion 7): create an untracked
   `docs/guide/zz-scratch.md` holding a `console` block with
   `$ tcw work list --no-such-flag`; `test_documented_verbs_and_flags_exist`
   fails naming it; delete the file; it passes again. Say in the implement
   round that this was done and what the failure said.
5. Commit: `TCW-192: read commands written after a $ prompt in the docs check`.

**Done when:** both test files pass and the mutation check failed as
expected.

## Step 2 — The convention check and its explanation (spec Design 5, Design 1)

Files: `tests/test_doc_samples.py` (new), `examples/README.md`.

1. `examples/README.md`: add a section `## Samples in the guides` at the
   end. In plain words it says: some command samples in `README.md` and
   `docs/guide/` were run in these examples; each is marked by an HTML
   comment `<!-- tcw-example: <folder> -->` right before it, naming the
   project folder under `examples/`; lines starting `$ ` are the commands
   and the rest is exactly what they printed, standard output and standard
   error together; each sample ran from a fresh copy of its setup (the files
   git lists, as `copy_setup` in `tests/test_examples.py` makes it), with
   personal configuration off and no other `TCW_` variable set; a sample may
   move or copy a whole project folder in its copy to show a project that is
   missing or found twice; `<clone>` in the output stands for the folder
   that holds `examples/`, that is, where TCW was cloned; dates that a
   command writes when it runs (a new item's folder, a comment's time) show
   the day the sample was captured. It tells a reader to run a sample in a
   copy, as the section "Before you run anything" already says.
2. `tests/test_doc_samples.py`, with a module docstring saying what it
   checks and that re-running samples is TCW-193:
   - `DOCS = [REPO / "README.md", *sorted((REPO / "docs/guide").glob("*.md"))]`.
   - `sample_problems(text: str, examples: Path) -> list[str]`: finds each
     line matching `^(\s*)<!-- tcw-example: (\S+) -->$` and reports, with
     the line number: (1) `examples / folder / ".tcw/tcw-config.yaml"` is
     not a file; (2) the next line is not the same indentation followed by
     ```` ```console ````; (3) no line of the block, after the indentation,
     starts `$ tcw `; (4) a line of the block contains `/Users/`, `/home/`,
     `/private/`, `/tmp/`, `/var/` or `C:\`.
   - `test_every_marked_sample_follows_the_convention`, parametrized over
     `DOCS`: `sample_problems` returns nothing.
   - Four tests, one per rule, each feeding `sample_problems` a short
     made-up text that breaks that rule (a marker naming `no/such`, a
     marker followed by ```` ```text ````, a block with only output lines,
     a block holding `/Users/someone/x`) and asserting one problem naming
     the line; plus one well-formed text with no problems.
   - `test_examples_readme_explains_the_samples`: `examples/README.md`
     has a line `## Samples in the guides` and mentions `<clone>` and
     `tcw-example`.
3. Run `.venv/bin/pytest tests/test_doc_samples.py tests/test_documented_cli_surface.py -q`.
   No document carries a marker yet, so the parametrized test passes on
   every file; the rule tests prove each check can fail.
4. Commit: `TCW-192: check the marked samples' convention and explain it in examples/README.md`.

**Done when:** the new module passes and its rule tests each see their
problem.

## Step 3 — A capture helper, kept outside the repository

A script in the session's scratch folder (never under the repository, never
committed), `capture.py`, run with the worktree's `.venv/bin/python`. It
takes a setup, a project folder and a list of command lines, and prints the
finished marked block. It does exactly what rules 2 to 5 say:

1. Make a fresh temporary folder `T` and resolve it (`Path.resolve()`, so
   macOS's `/var` → `/private/var` is accounted for).
2. Copy the files `git -C <worktree> ls-files --cached --others --exclude-standard -z -- examples/<setup>/`
   lists into `T/examples/<setup>/…`, keeping their paths.
3. Environment: `os.environ` with every key starting `TCW_` removed, then
   `TCW_NO_PERSONAL_CONFIG=1`, `PYTHONUNBUFFERED=1`, and `PATH` with
   `<worktree>/.venv/bin` first.
4. Start in `T/examples/<folder>`. For each command line: a line
   `cd <dir>` changes the folder; any other line runs as
   `subprocess.run(["sh", "-c", line], cwd=..., stdin=subprocess.DEVNULL, stdout=PIPE, stderr=STDOUT, env=...)`.
   Record `$ <line>` and then the output, without its last newline.
5. Replace every occurrence of `str(T)` and of its unresolved form with
   `<clone>`. Then stop with an error if the text still holds `/Users/`,
   `/home/`, `/private/`, `/tmp/` or `/var/`.
6. Print `<!-- tcw-example: <folder> -->`, ```` ```console ````, the lines
   and ```` ``` ````, all indented by a given number of spaces for samples
   inside list items (C2, M6, M7).

Try it on F6 (`unary/bookshelf`: `tcw work docs`, `tcw work docs --json`)
and read the result against a run by hand.

**Done when:** the F6 block it prints matches a run by hand in a copy.

## Steps 4 to 9 — Convert the samples, one document per step

For every converted sample:

- Capture it with the helper from the commands listed below, and paste the
  block in place of the old one, keeping the old block's indentation.
- Rewrite the sentence or two that introduce it (spec Design 3): name the
  example project, link the setup's README with a path relative to the
  document, replace the old sample's made-up names with the example's, and
  state the exit code the command really gave where the text states one.
  Change nothing else in the surrounding prose.
- Where the sample writes, its introducing text says it changes files and
  to run it in a copy of the setup (the explanation in
  `examples/README.md` can be linked).
- The first sample in each document whose output holds `<clone>` says, in
  its introducing text, that `<clone>` stands for the folder TCW was cloned
  into.
- Output is pasted whole (rule 5). If a command prints something the plan
  did not expect (a refusal, a different count), do not adjust the output:
  change the command to one that shows what the guide teaches, or stop and
  record it in the implement round; a sample that cannot be converted stays,
  with the reason recorded.

After each document:

- `.venv/bin/pytest tests/test_doc_samples.py tests/test_documented_cli_surface.py tests/test_docs_describe_3_0.py tests/test_docs_describe_4_0.py tests/test_possessive_wording.py -q`
  passes;
- `git -C <worktree> diff -U0 | grep -nE '/Users/|/home/|/private/|/tmp/|/var/'`
  prints nothing;
- the document's marker count, `git -C <worktree> grep -c 'tcw-example:' -- <document>`,
  equals its convert count in the spec's Design 2;
- commit, `TCW-192: real samples from the examples in <document>`.

The commands for each sample follow. Text given on standard input uses
`printf '...' |` (rule 3), with no apostrophe inside the quotes.

### Step 4 — `README.md` (R2, R3, R4)

- **R2**, `unary/bookshelf`:
  `printf 'A book a member gives to the shelf.\n' | tcw taxonomy add Donation`;
  `tcw taxonomy add "Book Donations" --kind feature --vocab donation`;
  `tcw taxonomy list`.
- **R3**, `unary/bookshelf`:
  `printf 'A member asks the desk for a book by its title.\n' | tcw capabilities add lending/request-a-book "Request a book" --status Missing`;
  `tcw capabilities list --status Missing`;
  `tcw capabilities set lending/request-a-book --status Supported`.
- **R4**, `unary/bookshelf`:
  `printf 'Members leave books on the shelf for others to borrow.\n' | tcw work new "Accept donated books"`;
  `tcw work advance 2026-12-10-email-a-reminder-before-a-loan-is-due`
  (a checked-in item at `request`, moving to `spec`);
  `tcw work list`.

The README's samples sit in the short introduction to each part; their
introducing sentence links `examples/unary/README.md`.

### Step 5 — `docs/guide/cli.md` (C1 to C7)

- **C1**, `complex/shop`:
  `tcw -C ../shop-mobile capabilities set checkout/pay --status Partial --field "Gaps=Gift cards are not taken yet"`;
  `tcw capabilities show checkout/pay --scope down`.
  The text at `:170-171` becomes: run in `shop`, whose child `shop-mobile`
  sets its own status.
- **C2** (inside a list item, 4 spaces), `complex/shop`:
  `mv ../shop-mobile ../libraries/`; `tcw work list --scope down`.
  The text drops "(the reason is shortened here)", since nothing is
  shortened now.
- **C3**, `complex/shop`: C1's `set` line, then
  `tcw capabilities list --scope down --namespace checkout --json`.
  The text at `:276-277` names `shop` and its children `shop-web` (which
  sets no status of its own) and `shop-mobile` (which does).
- **C4**, `complex/shop`: C1's `set` line, then
  `tcw capabilities list --scope down --namespace checkout --project shop-mobile --json`.
- **C5**, `simple-inheritance/recipes-mobile`: `mkdir ../elsewhere`;
  `mv ../recipes ../elsewhere/`; `tcw capabilities list --json`.
  The text says `recipes-mobile`'s parent `recipes` is not on this machine.
- **C6**, `unary/bookshelf`:
  `printf 'Members leave books on the shelf for others to borrow.\n' | tcw work new "Accept donated books"`;
  `printf 'The desk asks for the notice in large type.\n' | tcw work comment bookshelf.work/2026-12-10-search-by-author`.
- **C7**, `unary/bookshelf`:
  `printf 'Tell the member by email as well as on the shelf slip.\n' | tcw work new "Send the notice by email" --parent 2026-12-10-reserve-a-book`.

C8 and C9 stay.

### Step 6 — `docs/guide/configuration.md` (F4, F6)

- **F4**, `simple-inheritance/recipes-mobile`: `mkdir ../elsewhere`;
  `mv ../recipes ../elsewhere/`; `tcw work tags list`. Exit code 7, as the
  text already says.
- **F6**, `unary/bookshelf`: `tcw work docs`; `tcw work docs --json`. The
  trailing comments of the old block (`# path, trigger, and what to write`)
  go: the output shows it.

F1, F2, F3 and F5 stay.

### Step 7 — `docs/guide/multi-repo.md` (M2, M5, M6, M7, M9, M10)

- **M2**, `complex/shop`: `tcw project info`. The sentence before it
  becomes: in the `complex` example, `shop` lists `company` and then
  `payments`, and `tcw project info` run in `shop` shows the order. The
  bullets above it, about the `app` example, stay as they are (TCW-41).
- **M5**, `simple-inheritance/recipes-mobile`: `cp -R ../recipes ../recipes-copy`;
  `tcw capabilities list` (exit code 1).
- **M6** (list item, 4 spaces), `simple-inheritance/recipes-mobile`:
  `mkdir ../elsewhere`; `mv ../recipes ../elsewhere/`; `tcw taxonomy list`.
  The text drops nothing else; the old `…` is gone because the real
  message is whole.
- **M7** (list item, 4 spaces), `simple-inheritance/recipes-mobile`: as F4.
- **M9**, `complex/shop-web`:
  `tcw work edit shop.work/2026-12-10-launch-the-new-storefront --priority high`
  (refused, exit code 3, writes nothing).
- **M10**, `complex/shop-web`:
  `tcw -C tcw://shop.path/ work edit shop.work/2026-12-10-launch-the-new-storefront --priority high`;
  `printf 'Show the total before the customer pays.\n' | tcw -C ../shop-mobile work new "Show the order total" --parent shop.work/2026-12-10-launch-the-new-storefront`.
  The output's `not nested:` line is explained by the guide's existing
  text about a parent in another project.

M1, M3, M4, M8 and M11 to M15 stay.

### Step 8 — `docs/guide/taxonomy-and-capabilities.md` (T1 to T3, T5 to T11)

- **T1**, `unary/bookshelf`:
  `printf 'A book a member gives to the shelf.\n' | tcw taxonomy add Donation`;
  `printf 'Someone who runs the shelf.\n' | tcw taxonomy add Volunteer`;
  `tcw taxonomy add Rota --parent volunteer`;
  `tcw taxonomy add Note --parent loan --slug memo`;
  `tcw taxonomy add Receipt --parent loan --flat`;
  `tcw taxonomy add "Book Donations" --kind feature --vocab donation`;
  `tcw taxonomy list`; `tcw taxonomy list --scope up`;
  `tcw taxonomy show loan/due-date`; `tcw taxonomy search shelf`;
  `tcw taxonomy path`.
  This keeps every form the old block taught: plain, from standard input,
  `--parent`, `--slug`, `--flat`, `--kind feature --vocab`, and the five
  reading commands.
- **T2**, `unary/bookshelf`:
  `printf 'What a member owes for a late book.\n' | tcw taxonomy add Fine --label area=lending`;
  `tcw taxonomy set shelf --label area=catalogue --label tier=core`;
  `tcw taxonomy set shelf --label tier=`;
  `tcw taxonomy list --label area=lending`.
- **T3**, `unary/bookshelf`:
  `printf 'A member asks the desk for a book by its title.\n' | tcw capabilities add lending/request-a-book "Request a book" --status Supported`;
  `tcw capabilities add bulk "Request several books at once" --status Missing --parent lending/request-a-book`;
  `tcw capabilities list`; `tcw capabilities list --status Missing`;
  `tcw capabilities list --scope up`;
  `tcw capabilities show lending/fines`; `tcw capabilities search renew`;
  `tcw capabilities drift`;
  `tcw capabilities set lending/request-a-book --status Partial --field "Gaps=Not at the weekend desk"`;
  `tcw capabilities set lending/request-a-book --field "Subject=book,member"`;
  `tcw capabilities set lending/request-a-book --status Supported --field "Gaps="`;
  `tcw capabilities rm lending/request-a-book/bulk`.
  `drift` prints nothing in a project with no parents; that is shown as it
  is, and the text keeps its pointer to "Drift" below.
- **T5**, `unary/bookshelf`: a `taxonomy rename` and a
  `capabilities move ... --into ...` whose output is short. Start from
  `tcw taxonomy rename due-date return-date` and
  `tcw capabilities move lending/fines --into catalogue`; run each in a
  copy first, and if either prints a long list of "not rewritten" lines
  (TCW-191 review round 1), pick another checked-in term or capability and
  record the choice in the implement round.
- **T6**, `simple-inheritance/recipes-mobile`:
  `tcw capabilities show recipes/add-a-recipe`. The text before it names
  `recipes-mobile` and the parent `recipes`, and says the override was
  written by `tcw capabilities set` (the example's README, row 15, says
  so).
- **T7**, `simple-inheritance/recipes-mobile`:
  `tcw capabilities reset recipes/add-a-recipe`;
  `tcw capabilities show recipes/add-a-recipe --scope up`.
- **T8**, `simple-inheritance/recipes-mobile`:
  `tcw -C ../recipes capabilities rm recipes/view-a-recipe`;
  `tcw validate` (exit code 1).
- **T9**, `complex/shop`: `tcw capabilities rm checkout/pay`;
  `tcw capabilities list --scope up`. The text names `company` and
  `payments` as the two parents.
- **T10**, `complex/shop`:
  `tcw -C ../shop-mobile capabilities set checkout/pay --status Partial --field "Gaps=Gift cards are not taken yet"`;
  `tcw capabilities list --scope down`;
  `tcw capabilities list --scope down --namespace checkout --json`.
  The old block's third command, `show --scope down`, is T11's sample, so
  it moves there rather than printing the same output twice.
- **T11**, `complex/shop`: the same `set` line, then
  `tcw capabilities show checkout/pay --scope down`. The text before it
  names `shop`, which inherits `checkout/pay` from `payments` and keeps its
  own object there, and its children `shop-web` (inherits unchanged) and
  `shop-mobile` (sets `Partial`).

T4 and T12 stay.

### Step 9 — `docs/guide/work.md` (W3 to W6)

- **W3**, `unary/bookshelf`:
  `tcw work advance 2026-12-10-show-a-book-s-shelf-on-its-page --to completed --force --reason "agreed at the volunteers' meeting"`;
  `tcw work show 2026-12-10-show-a-book-s-shelf-on-its-page`.
  The text says the comment is the last part of the `show` output.
- **W4**, `unary/bookshelf`:
  `printf 'A member can renew by replying to the reminder email.\n' | tcw work new "Renew from the reminder email" --priority high --tag feature`;
  `printf 'Count the days the shelf is closed.\n' | tcw work new "Skip closed days" --parent 2026-12-10-reserve-a-book`;
  `tcw work list --stage review --tag feature`;
  `tcw work show bookshelf.work/2026-12-10-search-by-author`;
  `tcw work edit bookshelf.work/2026-12-10-search-by-author --assignee robin --effort medium`.
  The tags `--tag` and `--stage` use must exist in `bookshelf`'s
  `work.tags` and on a checked-in item; check with `tcw work tags list` and
  adjust the tag or stage before capturing, recording any change.
- **W5**, `unary/bookshelf`:
  `tcw work rename 2026-12-10-reserve-a-book hold-a-book`. It has a nested
  child, so it prints two `->` lines, as the text describes, after the
  lines naming each file it rewrote.
- **W6** (list item, 4 spaces), `simple-inheritance/recipes-mobile`:
  `tcw work tags rm bug` (refused, exit code 3, writes nothing).

W1 and W2 stay.

**Done when (Steps 4 to 9):** every row the spec marks convert carries a
marker naming the folder its row gives (criterion 1); the marker counts per
document are README 3, `cli.md` 7, `configuration.md` 2, `multi-repo.md` 6,
`taxonomy-and-capabilities.md` 10, `work.md` 4, and 0 in the other guides;
every stays block is unchanged (`git -C <worktree> diff main -- <document>`
shows no hunk inside one).

## Step 10 — Documentation Sync

Invoke the `documentation-sync` skill to confirm the list, then:

- `README.md` [Public-API]: done in Step 4. Reread the changed parts: still
  plain, and still a short introduction per part.
- `docs/guide/<topic>.md` [Guide-Topic-Change]: done in Steps 5 to 9.
- `docs/guide/jira.md` [Jira-Change]: does not fire; unchanged.
- `examples/<setup>/README.md` [Public-API]: `examples/README.md` done in
  Step 2; the three setup READMEs are unchanged.
- `docs/release-notes/upcoming/TCW-192-use-real-output-from-the-example-projects-in-the-readme-and-guides.md`
  [Public-API]: write it as `docs/release-notes/upcoming/README.md` says.
  Plain words: the command samples in the README and guides are now real
  runs in the example projects under `examples/`, so you can run them
  yourself and get the same answer; each says which example it came from;
  `examples/README.md` explains how.
- `docs/changelogs/upcoming/TCW-192-use-real-output-from-the-example-projects-in-the-readme-and-guides.md`
  [Any-Code-Change]: `## Changed`: the samples, by document, now captured
  from `examples/` and marked `<!-- tcw-example: … -->`. `## Internal`: the
  docs check reads `$ tcw` lines and skips output lines; the new
  `tests/test_doc_samples.py`.
- `skills/…`, `skills/configure/references/…`, `docs/use-cases.md`: do not
  fire.

Run `.venv/bin/pytest tests/test_upcoming_entries.py -q`. Commit:
`TCW-192: release notes and changelog entries`.

**Done when:** both entry files exist and the test passes (criterion 12).

## Step 11 — Whole suite, and the implement round

1. From the worktree root, bare `.venv/bin/pytest` passes (criterion 11),
   as CI runs it.
2. `git -C <worktree> diff --stat main` lists only the files criterion 10
   allows.
3. `git -C <worktree> diff main | grep -nE '/Users/|/home/|/private/|/tmp/'`
   prints nothing, and the diff names no real person (criterion 9).
4. Write the implement round in the primary checkout, at the path
   `tcw work path TCW-192 implement --next` prints there: what was done,
   the commits, the test results, the Step 1 mutation result, every
   command changed from this plan and why, every sample that turned out
   not convertible and why, and anything found in TCW itself.
5. Tell the lead the round is written; the lead advances the item and
   arranges the multi review and qa.

## Verification (what the tests cannot check)

- **The samples are real (criterion 3).** No test re-runs them until
  TCW-193. The reviewer re-runs at least ten marked samples with the Step 3
  helper or by hand, as rules 3 and 4 say, including one from each setup,
  one that moves a project folder (C2, C5, F4, M5, M6 or M7), one with
  `--json`, and one refused with a non-zero exit code (M9, W6, F4 or T8),
  and compares them line by line, allowing only the capture-day dates.
- **No elision (criterion 4).** The reviewer searches the marked blocks
  for `…` and `...`; any hit must be text `tcw` itself printed (for
  example the `…` at the end of M9's message, which the real refusal
  prints).
- **Introducing text (criterion 5).** Read each converted sample with the
  sentences before it: the example is named and linked, and no old made-up
  name remains in them.

## After review and qa accept — merging

1. `git -C <worktree> rebase main`. **TCW-195 runs in parallel** on branch
   `impl-195`, and whichever of the two merges second rebases onto the
   other and resolves the conflicts. If TCW-195 landed first, expect:
   - conflicts in `README.md` (its contributor section moved to
     `CONTRIBUTING.md`): keep TCW-195's structure and this item's samples
     R2 to R4, which sit in the parts that stay in the README;
   - link-target changes in `docs/guide/*.md` near converted samples: keep
     both;
   - its folder-map test (`tests/test_documentation_layout.py`, map in
     `docs/development/documentation.md`): every Markdown file this item
     adds must match exactly one row. The two upcoming entry files fall
     under the `docs/release-notes/**` and `docs/changelogs/**` rows, and
     `tests/test_doc_samples.py` is not Markdown. If this item has gained
     any other new Markdown file, add its row to the map in the same
     commit;
   - its permanent link check over every tracked Markdown file: the links
     this item adds from the guides and README to `examples/<setup>/README.md`
     must resolve.
   If TCW-41 or TCW-197 landed first, conflicts in `docs/guide/*.md`:
   keep their wording and this item's samples. If this item lands first,
   TCW-195 does the rebasing; nothing here changes.
2. If the rebase brought in any change to `tcw/` that alters a command's
   output (TCW-50, for one), re-capture every marked sample from the
   rebased worktree with the Step 3 helper, and commit
   `TCW-192: recapture the samples after rebasing`.
3. Bare `.venv/bin/pytest` passes again.
4. `git -C /Users/brian/Projects/TCW merge --ff-only impl-192`, done only
   once the lead says review and qa have accepted.
5. Remove the worktree (`git -C /Users/brian/Projects/TCW worktree remove .claude/worktrees/impl-192`)
   and the branch.

## Criteria to steps

| Criterion | Step |
| --- | --- |
| 1 | 4 to 9 |
| 2 | 4 to 9 (stays blocks untouched; checked in "Done when") |
| 3 | 3 to 9; Verification |
| 4 | 3 (helper never cuts); Verification |
| 5 | 4 to 9; Verification |
| 6 | 2 |
| 7 | 1 |
| 8 | 2 |
| 9 | 3 (helper refuses leftover paths); 4 to 9; 11 |
| 10 | 11 |
| 11 | 11; after rebasing |
| 12 | 10 |
