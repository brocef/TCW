# Plan — Fix the five places where the skills and the README disagree with TCW or are broken

Carried over from TCW-197's plan, "Child 1 — the disagreements", with the
corrections listed at the end. Line numbers are those of `main` at `e688125c`
(2026-12-11); each step also quotes the text it changes, so it still finds its
place after lines move.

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

This item changes skill text and the README only, nothing under `tcw/`, so
the rule against driving the lifecycle with `tcw` while TCW's own code is
being changed does not apply. Lifecycle moves are made with
`tcw work advance` from the primary checkout (`/Users/brian/Projects/TCW`),
after `source ~/.bashrc` for the Jira credentials. The item's own folder
(implement round, review and qa rounds) is written in the primary checkout,
where `tcw work` writes it; every change to skills and the README is made in
the worktree and committed on its branch.

## Step 0 — Move to implement, and make the worktree

1. From the primary checkout: `git -C /Users/brian/Projects/TCW pull --ff-only`,
   then `tcw work advance TCW-200` (spec → plan was done before this; this
   move is plan → implement). The move's hook commits the item folder on
   `main`.
2. Make the worktree and its branch, following the existing
   `.claude/worktrees/impl-<number>` pattern (the folder is ignored through
   `.git/info/exclude`):
   `git -C /Users/brian/Projects/TCW worktree add .claude/worktrees/impl-200 -b impl-200 main`.
3. Give it its own virtual environment, a private Python installation inside
   the worktree, as `AGENTS.md` "Working in a git worktree" says. From
   `/Users/brian/Projects/TCW/.claude/worktrees/impl-200`:
   `python -m venv .venv`, then `.venv/bin/pip install -e '.[dev]'`.
4. From the worktree's root, run `.venv/bin/pytest` (bare, as CI runs it) and
   record that it passes. If it does not, stop and report the failures: they
   are not this item's to fix.
5. From the worktree's root, record two baselines for later steps, into the
   scratch folder (not the repository):
   - the near-copy scan:
     `.venv/bin/python /Users/brian/Projects/TCW/docs/work/TCW-197-give-each-fact-in-the-guides-and-skills-one-owner-and-remove-the-copies/resources/near_copy_scan.py . 5 20 0.8 containment`
     (today it prints the `work.md:277` / `configuration.md:320`,
     `projects.md:128` / `multi-repo.md:178` and `stores.md:94` /
     `taxonomy-and-capabilities.md:248` pairs, the "Web editing" pair between
     the capabilities and taxonomy skills, and the "Version check" pairs
     between `SKILL.md` files);
   - the split-table check of step 3 (today it prints
     `skills/configure/references/work.md:241` and `:319`).

From here on, every file change is made in the worktree, every `pytest` is
`.venv/bin/pytest` run from the worktree's root, and each step's change is
committed on `impl-200` with a message starting `TCW-200:` and no
co-authoring line.

**Done when:** the item's stage is `implement`, the worktree exists on
branch `impl-200`, `.venv/bin/python -c "import tcw; print(tcw.__file__)"`
run from the worktree's root prints a path inside the worktree, the baseline
suite passes, and the two baselines are saved.

## Step 1 — The "before" evals (AC-7). Paid: ask the user first

Before any skill is edited, tell the user that this runs 4 cases × 3 runs =
12 Claude Code sessions now and 12 more after the change (step 8), and wait
for a yes. If the user says no, record that in the implement round, skip
steps 1 and 8, and leave AC-7 open for the user.

The runner (`evals/run_evals.py`) runs every arm of a case and has no option
for one arm; per the user's decision, no `--arm` option is added. Call its
`run_one` for the with-skill arm directly, from the worktree's root, so the
runner's `REPO` (`evals/run_evals.py:49`) is the worktree and the spawned
session loads this branch's plugin and `tcw`:

```sh
for n in 1 2 3; do
  .venv/bin/python -c "
import sys; from pathlib import Path
from evals.run_evals import load_cases, run_one
cases = {c['id']: c for c in load_cases()}
for cid in ('B1', 'B2', 'B9', 'B11'):
    e = run_one(cases[cid], 'with-skill', Path(sys.argv[1]) / cid / 'with-skill')
    print(cid, e['exit_status'], e['num_turns'], e['capped'], e['isolation_problems'])
" eval-runs/200-before-$n
done
for n in 1 2 3; do .venv/bin/python -m evals.grade eval-runs/200-before-$n; done
```

`eval-runs/` is ignored by git. `evals.grade` exits 1 when any assertion
fails or any run has an isolation problem; read its output rather than its
exit code alone.

**Done when:** each of the 12 runs has a `timing.json` with an empty
`isolation_problems`, and the pass count of each assertion of each case, out
of three (capped runs shown as capped, not as failures), is in a table kept
for the implement round. A run with an isolation problem measured the wrong
plugin or `tcw`: fix the cause and run it again before going on.

## Step 2 — D5: the folder name (AC-5)

`tcw work rename --help` says `new_name` is "the new words after the date or
key", and `docs/guide/work.md:436-437` says rename keeps "its date
(filesystem) or its ticket key (Jira)". Change four sentences to say the same:

- `skills/work/references/commands.md:54`: "The folder is `<date>-<words>`,"
  → the folder is its date (filesystem) or its ticket key (Jira), then the
  title's words,
- `skills/work/references/commands.md:20`, the rename row: "the words after
  the date" → "the words after the date or ticket key" (pad the row to its
  table's column widths only if the new text is longer than the cell; the
  check below is what matters);
- `skills/work/references/commands.md:121`: "changes the words after the date,
  keeping the date" → "changes the words after the date or ticket key,
  keeping it";
- `skills/work/SKILL.md:118`: "changes the words after the date" → "changes
  the words after the date or ticket key".

**Done when:**
`grep -rn "after the date\|keeping the date\|<date>-<words>" skills docs/guide README.md agents`
finds only lines that also name the key, and
`.venv/bin/pytest -q tests/test_documented_cli_surface.py tests/test_shipped_text.py tests/test_exit_code_tables.py`
passes. Keep, for the implement round, each old sentence with its file and
line, marked "corrected; now true in Jira mode as well".

## Step 3 — D4: the hook variables table (AC-4)

In `skills/configure/references/work.md`, move the paragraph beginning
"`TCW_SLUG` keeps the name slug, a nickname for the full identifier." and
ending "for one in the user-wide file, that file's folder." (`:315-318`) to
just after the `| \`TCW_REASON\` |` row, **word for word**, so the
`TCW_FORCED` and `TCW_REASON` rows follow the `TCW_CONFIG_DIR` row
directly. Pad those two rows to the column widths of the rows above them.

Do **not** edit the "Binding kinds" table or its paragraph ("For
`.tcw/tcw-config.yaml` and `.tcw/tcw-config.local.yaml`, "the folder of the
file that declares it" …"). TCW-196 repairs that table and rewrites that
paragraph on branch `impl-196` (its plan, Step 5); editing it here would
collide with it. Step 11 checks that it reached `main`.

The split-table check (it reports a table row that follows a non-table line
without a separator row under it):

```sh
.venv/bin/python - <<'EOF'
from pathlib import Path
for f in [*Path('skills').glob('**/*.md'), *Path('docs/guide').glob('*.md'), Path('README.md')]:
    lines, fence = f.read_text().splitlines(), False
    for i, l in enumerate(lines):
        if l.strip().startswith('```'): fence = not fence
        if fence or i == 0: continue
        prev, nxt = lines[i-1], (lines[i+1] if i+1 < len(lines) else '')
        if l.lstrip().startswith('|') and prev.strip() and not prev.lstrip().startswith('|') \
           and not (nxt.strip() and set(nxt.replace('|', '').strip()) <= set('-: ')):
            print(f'{f}:{i+1}')
EOF
```

**Done when:** the check prints only the "Binding kinds" line
(`skills/configure/references/work.md:241` today), or nothing if `main`
already holds TCW-196 and the branch was started from it;
`git diff main -- skills/configure/references/work.md` shows only lines
moved, plus the padding of the two rows; and
`.venv/bin/pytest -q tests/test_configuration_text_home.py` passes. No
sentence is removed, so this step adds nothing to the removed-sentence list.

## Step 4 — D1: `work.jira.inbox-query` (AC-1)

1. From the primary checkout, `tcw work show TCW-95`. If TCW-95 has reached
   `completed` and its change already corrected
   `skills/configure/references/jira.md`, D1 is done: note that for the
   implement round and go to step 5.
2. Otherwise, in `skills/configure/references/jira.md`, section
   `### \`work.jira.inbox-query\``, replace the sentence "With
   `inbox-query`, it offers those and the tickets the query matches."
   (`:87-88`) with text saying: with `inbox-query`, the list also includes
   the tickets the query matches; either way it holds only tickets adopting
   would accept: in this Jira project, at the inbox or the request stage's
   status, with no TCW Item and not belonging to another TCW project, and
   with no folder already named for the key. Check each condition against
   `tcw/work/jira/tickets.py:75-85` (`inbox()`), and do not copy the
   guide's sentence word for word (step 7 would flag it).
3. From the primary checkout, comment on TCW-95:
   `tcw work comment TCW-95`, with standard input: "TCW-200 corrected
   `skills/configure/references/jira.md` (`work.jira.inbox-query`) to say what
   `inbox()` in `tcw/work/jira/tickets.py` does today: the query's tickets are
   offered only when adopting would accept them. What is left here is whether
   the code should change."

**Done when:** the new text names each of the four filters of `inbox()`,
`.venv/bin/pytest -q tests/test_configuration_text_home.py tests/test_docs_describe_3_0.py`
passes, and the comment is on TCW-95. The replaced sentence goes on the
removed-sentence list, marked "corrected; the list never held tickets
adopting would refuse".

## Step 5 — D2: cut the three provisioning copies to one sentence each (AC-2)

The link target is `docs/guide/multi-repo.md#where-a-clone-may-be-placed`
(heading `### Where a clone may be placed`, `:516`), which lists the cases
(`:523-562`) and both ways past a refusal (`:564-577`). Each file gets the
same sentence, in its own words where the context needs it: where
provisioning may place a clone is limited; when it refuses, report the
refusal, do not retry, and offer the user the ways past it that
[Where a clone may be placed](<relative path>#where-a-clone-may-be-placed)
lists. It names no case and no way past.

- `skills/configure/SKILL.md:47-55`: keep "An item for another project is
  made in that project, by running the command there with `tcw -C <folder>`;
  the `work` skill covers it." and "Where a related project is missing,
  `tcw project provision` fetches it". Replace everything from ", but a
  manifest other than the active project's own two …" to the end of the
  paragraph ("… in the TCW repository has the rest.") with the sentence,
  linking `../../docs/guide/multi-repo.md#where-a-clone-may-be-placed`.
  TCW-196 adds a paragraph a few lines above this one (after the table of
  references); do not touch it.
- `skills/configure/references/projects.md:195-207`, "Fetching a related
  project": keep the first two sentences (what a command says when a
  project is missing; `tcw project provision` clones each missing project
  and store it can and never updates one already here). Replace "A manifest
  other than the active project's own two may place a clone only …" through
  "… has the cases this sentence leaves out and the exit codes." with the
  sentence, linking
  `../../../docs/guide/multi-repo.md#where-a-clone-may-be-placed`.
- `skills/work/SKILL.md:148-166`, the exit 5 bullet: keep its text up to
  "`tcw project provision <id>` fetches it when a manifest entry gives its
  repository." Replace "Where the fetched copy may go is limited." through
  "… gives the cases this leaves out." with the sentence, linking
  `../../docs/guide/multi-repo.md#where-a-clone-may-be-placed` and keeping
  the words "in the TCW repository" after the link, as
  `skills/configure/SKILL.md` writes it.

Do not change `skills/setup/references/project.md` ("Where a clone may go")
unless the user has answered the spec's open question with (b). If they
have, cut it the same way (keep its last sentence's pointer as a link,
`../../../docs/guide/multi-repo.md#where-a-clone-may-be-placed`), add B12 to
the case list of steps 1 and 8, and add its sentences to the
removed-sentence list.

**Done when:**

- `grep -n "hidden\|home folder\|tcw-manifest.local.yaml\|directly inside" skills/configure/SKILL.md skills/configure/references/projects.md skills/work/SKILL.md`
  finds no line of the placement rules (read any other hit and say in the
  round why it stays);
- `.venv/bin/pytest -q tests/test_docs_describe_3_0.py tests/test_documented_cli_surface.py tests/test_shipped_text.py`
  passes; it checks the links in the two `configure` files and their anchor,
  since both files are in `owned_paths()`;
- the link in `skills/work/SKILL.md`, which that test does not yet scan, is
  checked by hand from the worktree's root:
  `.venv/bin/python -c "import sys; sys.path[:0]=['tests','.']; import test_docs_describe_3_0 as t; print(t.link_problems('skills/work/SKILL.md', open('skills/work/SKILL.md').read()))"`
  prints `[]`.

Each removed sentence goes on the removed-sentence list with "`docs/guide/multi-repo.md`,
Where a clone may be placed" as where its fact lives, naming the bullet of
that section that states it (the trusted own manifests; directly inside
the folder holding the owner's repository; never the home folder, above it
or hidden below it; the way out, and that the entry needs a `repository`).

## Step 6 — D3: the README's Node.js sentence (AC-3)

Replace `README.md:104-105`, "Git installation also installs the
repository's Node.js package dependencies, which support the TCW web app;
local-path installation uses the checkout directly.", with wording that keeps
both facts and removes the misreading: a git install also installs the
Node.js packages the repository lists, which are used only to rebuild the
web app from its sources; TCW itself, `tcw serve` included, needs no Node.js
(see CLI below); a local-path install uses the checkout directly.

**Done when:** the new sentence agrees with `README.md:120-121` and
`skills/setup/references/install.md:77-80`;
`grep -n -i "node" README.md skills/setup/references/install.md docs/guide/web-viewer.md`
shows no line saying TCW or `tcw serve` needs Node.js; and
`.venv/bin/pytest -q tests/test_docs_describe_3_0.py` passes (it holds
`test_the_web_app_and_the_cli_requirements_do_not_need_node`). The README is
not a skill, so nothing goes on the removed-sentence list.

## Step 7 — No new close copy (AC-9)

Run the near-copy scan of step 0.5 again over the worktree and compare it
with the baseline.

**Done when:** it prints the same pairs as the baseline, allowing for line
numbers that only moved. A new pair means a new sentence repeats another
document's wording; reword the new sentence and run it again.

## Step 8 — The "after" evals (AC-7)

Only if the user said yes at step 1. Run the commands of step 1 again,
writing to `eval-runs/200-after-$n`, under the same yes.

**Done when:** each of the 12 runs has an empty `isolation_problems`, and
the implement round's table shows, per case and per assertion, the runs
passed before and after, out of three each. If an assertion passes fewer
times after than before, read those transcripts, say in the round whether
the change caused it, and stop for the user before moving to review.

## Step 9 — Documentation Sync

The block below, carried out in the worktree and committed on `impl-200`.
Invoke the `documentation-sync` skill to check it.

**Done when:** the two new entry files exist and every entry below has been
evaluated as written.

## Step 10 — The implement round, the full suite, and the move to review

1. From the worktree's root, run `.venv/bin/pytest` (bare, as CI runs it).
   It must pass.
2. Check AC-9's "nothing else changes":
   `git -C /Users/brian/Projects/TCW/.claude/worktrees/impl-200 diff --stat main`
   lists only `README.md`, the skill files of steps 2–5, and the two entry
   files of step 9; `git diff main -- skills | grep '^[-+]#'` shows no heading
   change; no file under `tests/` changes.
3. Write the implement round at the path
   `tcw work path TCW-200 implement --next` prints (from the primary
   checkout). It holds:
   - the removed-sentence list (AC-8): one row per sentence removed or
     replaced in steps 2, 4 and 5, each with the file and line it was at,
     the sentence, and where its fact now lives (a heading) or why it is no
     longer true;
   - the D1 outcome of step 4, and the TCW-95 comment;
   - the eval table of steps 1 and 8, or the user's no;
   - the result of the split-table check, the near-copy comparison and the
     full suite;
   - the user's answer on the fourth provisioning copy, if one was given
     (AC-6).
4. From the primary checkout, `tcw work advance TCW-200` (implement →
   review).

**Done when:** every removed line that
`git -C /Users/brian/Projects/TCW/.claude/worktrees/impl-200 diff main -- skills`
shows is covered by a row of the list, the suite passes, and the item is at
`review`.

## Step 11 — Merge, after review and qa both accept

Review and qa run as usual; the branch stays unmerged through both. Once
both have accepted, and before the move to `completed` (so that its
`tcw validate` runs against the merged files):

1. Check whether `main` holds TCW-196's repair of the "Binding kinds" table:
   in the primary checkout, the split-table check of step 3 must not report
   `skills/configure/references/work.md` at the `generate` row. If TCW-196
   has not reached `main`, stop and ask the lead whether to wait for it or to
   repair the table here by moving its paragraph to just below the `command`
   row word for word (then re-run step 3's check and the suite, and add a
   line to the implement round).
2. Rebase `impl-200` on `main` in the worktree
   (`git -C /Users/brian/Projects/TCW/.claude/worktrees/impl-200 rebase main`).
   Expected conflicts: none, since TCW-196 changes different paragraphs of
   `skills/configure/SKILL.md` and `skills/configure/references/work.md`; if
   one appears, keep both changes. Rerun `.venv/bin/pytest` and the
   split-table check, which must now print nothing.
3. Merge into the primary checkout:
   `git -C /Users/brian/Projects/TCW merge --ff-only impl-200`, and run bare
   `pytest` there.
4. Remove the worktree
   (`git -C /Users/brian/Projects/TCW worktree remove .claude/worktrees/impl-200`)
   and delete the branch (`git -C /Users/brian/Projects/TCW branch -d impl-200`).
5. From the primary checkout, `tcw work advance TCW-200` to `completed`,
   which runs `tcw validate`.

Pushing is not part of this item. Nothing here closes a GitHub issue; the
item came from TCW-197, not an issue.

**Done when:** `main` holds the change, the suite passes on it, the split-table
check prints nothing, the worktree is gone, and the item is `completed`.

## Documentation Sync

Evaluated against every entry `tcw work docs` prints.

- `skills/<component>/SKILL.md` (Skill-Driven-Component): **fires**, and is
  the change itself (`skills/configure/SKILL.md`, `skills/work/SKILL.md`). No
  further edit.
- `skills/configure/references/<document>.md` (Configuration-Key-Change):
  **fires** for `work.jira.inbox-query`, whose description is corrected to
  say what the code does; step 4 is the update. The table repair in
  `work.md` and the cut in `projects.md` change no key's meaning.
- `README.md` (Public-API): **fires**; step 6 is the update. Nothing else in
  the README changes.
- `docs/release-notes/upcoming/TCW-200-fix-the-five-places-where-the-skills-and-the-readme-disagree-with-tcw-or-are-broken.md`
  (Public-API): **write it**, under `## Fixes`, in plain words for users: the
  configure skill now says correctly which Jira tickets `tcw work tickets list`
  offers when a project sets its own query; the README no longer suggests
  the web app needs Node.js; two tables in the configuration reference now
  display correctly; the work skill describes a Jira item's folder name
  correctly. Follow the folder's `README.md`.
- `docs/changelogs/upcoming/TCW-200-fix-the-five-places-where-the-skills-and-the-readme-disagree-with-tcw-or-are-broken.md`
  (Any-Code-Change): **write it**, under `## Fixed`: D1 to D5 with the files
  changed, and that the provisioning rules in the `configure` and `work`
  skills became one sentence and a link to
  `docs/guide/multi-repo.md#where-a-clone-may-be-placed`.
- `docs/guide/jira.md` (Jira-Change): does not fire; nothing a command does
  to a ticket changes, and the guide was already right.
- `docs/guide/<topic>.md` (Guide-Topic-Change): does not fire; no guide
  changes, and `multi-repo.md`'s "Where a clone may be placed" was already
  complete.
- `examples/<setup>/README.md` (Public-API): does not fire; no command or
  behavior changes.
- `docs/use-cases.md` (Project-Setup-Change): does not fire; behavior in no
  setup changes.

## Verification

What the tests cannot check, and how each is checked instead:

- **That a removed sentence was not steering an agent.** Review checks the
  removed-sentence list against the files, row by row (AC-8). The evals are
  the second check. No eval case exercises a provisioning refusal, so for D2
  the list is the only check; review reads the three new sentences against
  "Where a clone may be placed".
- **That the eval runs measured this branch.** Each run's `timing.json` has
  an empty `isolation_problems`, and `evals.grade` prints no `ISOLATION`
  line.
- **That the tables display.** QA opens `skills/configure/references/work.md`
  on GitHub, on the branch or after the merge, and sees the "Binding kinds"
  table with five rows and the hook variable table with eight, each one
  table. The split-table check is the mechanical version.
- **That the links work for a reader.** QA follows the three new links to
  "Where a clone may be placed" on GitHub.
- **The D1 wording against the code.** Review reads the new sentence against
  `tcw/work/jira/tickets.py:75-85`; no test compares prose with code.
- **Pi.** Still assumed, not checked: Pi installs from a git clone or a local
  checkout of the whole repository (`README.md:96`, `:100`), so
  `docs/guide/` is on disk beside the skills. Checking it needs Pi
  installed, which it is not on this machine; the QA plan lists it as not
  tested.

## Self-review against the acceptance criteria

| AC   | Covered by |
| ---- | ---------- |
| AC-1 | step 4 |
| AC-2 | step 5 |
| AC-3 | step 6 |
| AC-4 | step 3 (hook variables); step 11.1 (Binding kinds, by TCW-196 or here) |
| AC-5 | step 2 |
| AC-6 | steps 2–6 (each step's grep or check repeats the spec's sweep); step 10.3 (the user's answer on the setup copy) |
| AC-7 | steps 1 and 8 |
| AC-8 | step 10.3 |
| AC-9 | steps 7 and 10; step 11.2–3 after the rebase |

Every step traces to one of these, except step 0 (the move to implement and
the worktree, required by this repository's implement stage), step 9 (the
documentation entries) and step 11's merge and move to `completed` (the
user's decision on when to merge).

## Corrections to TCW-197's plan, child 1

- **"Binding kinds" is left to TCW-196.** TCW-197's step 1.3 moved that
  paragraph here; TCW-196 now repairs the table and rewrites the paragraph
  (commit `ae55276c` on `impl-196`). This plan repairs only the hook
  variables table, and checks the other at merge (step 11.1).
- **Lifecycle moves come from the primary checkout,** not from
  `.venv/bin/tcw` in the worktree, per the user's decision; the implement
  round is written there too.
- **Merge only after review and qa accept,** just before `completed`, per the
  user's decision (TCW-197's step 1.12 allowed "or the user asks").
- **The near-copy check compares with a baseline** taken at step 0, rather
  than with a list of four pairs: TCW-197's grep filter hides the "Web
  editing" pair, so the list it expected did not match what the command
  prints.
- **The fourth provisioning copy** in `skills/setup/references/project.md` is
  named, and handled only if the user says so (step 5).
- **Branch name** is `impl-200`, the worktree `.claude/worktrees/impl-200`,
  following TCW-196.
