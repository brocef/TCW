# Plan — Give each fact in the guides and skills one owner, and remove the copies

Line numbers below are those of `main` at `48b41a68` (2026-12-11). Each step
names the text it changes as well, so a step still finds its place after the
lines move.

## How the work is split

The spec's Design 7 splits the chosen (smaller) scope into two child items.
TCW-197 itself carries no change of its own: it is finished when both children
are.

| Order | Child | What it changes | Blocked by |
| ----- | ----- | --------------- | ---------- |
| 1 | **Fix the five places where the skills and the README disagree with TCW or are broken** | Six skill files and `README.md` (D1–D5, with O7 cut to one sentence in three skills). Runs the evals of AC-9 and keeps the removed-sentence list of AC-11. | nothing (see "Does child 1 need to wait for TCW-192?") |
| 2 | **Write down who owns each kind of documentation fact, and add tests that refuse new copies** | `docs/development/documentation.md` (the rules), `tests/test_docs_describe_3_0.py` (guard 1), new `tests/test_one_owner_per_fact.py` (guard 2), four entries in `.tcw/tcw-config.yaml` and their checks in `tests/test_repo_lifecycle.py` (guard 3). No skill text, so no evals. | TCW-195, which creates `docs/development/documentation.md` |

**Why child 1 goes first.** Child 2's near-copy test carries an allowed list of
the copies that exist when it is written. If child 1 landed second, its new
sentences would have to be checked against that test by whoever merges it;
landing first, child 1's sentences are simply part of the text child 2 measures.
Child 1 also has no blocker, so it can start now, while child 2 waits for
TCW-195.

**The two children can run at the same time** once TCW-195 has landed, because
no file is changed by both: child 1 changes skill files and `README.md`; child
2 changes tests, `.tcw/tcw-config.yaml` and
`docs/development/documentation.md`. If both are open at once, child 2 runs
its near-copy test again after child 1 merges (child 2, step 2.10).

### Does child 1 need to wait for TCW-192?

**Recommendation: no. Record no blocker on child 1, and remove the TCW-192
blocker from TCW-197 itself. The user decides.**

The reasons:

- TCW-192 changes the sample `tcw` commands and their output in `README.md` and
  `docs/` (its request, "Change the sample `tcw` commands and output in
  `README.md` and `docs/`"). Child 1 changes no sample output and no file under
  `docs/guide/`. Its only non-skill edit is the two prose lines
  `README.md:104-105`, in the Pi installation section, which hold no command
  output.
- The spec's reason for the blocker (Design 6: "this item starts from those
  files") was written for the full sweep, which would have rewritten guide
  sections around TCW-192's samples. Under the smaller scope nothing in child 1
  starts from them.
- If both touch `README.md` at once, git merges the two changes without help
  unless TCW-192 also rewrites lines 104-105, which would be outside its
  request. Whichever lands second sees any conflict at merge.
- Child 2 waits for TCW-195, and TCW-195 is itself blocked by TCW-192, so child
  2 already lands after TCW-192 without its own blocker.
- TCW-192 is at `request` and is blocked by TCW-191. Holding child 1 behind it
  would hold the three real drifts (D1, D2, D5) for no gain.

What would change this: if TCW-192's plan decides to rewrite the Pi
installation section of `README.md`, child 1's D3 step should wait for it or be
handed to it.

### Blockers to record when the children are made

- Child 1: none.
- Child 2: `--blocked-by` TCW-195.
- TCW-197: remove `blocked-by` TCW-192 if the user accepts the recommendation
  above; otherwise leave it, and nothing in the children's steps changes.

### Requests for the two children

Each is ready to pipe into `tcw work new "<title>" --parent TCW-197`.

#### Child 1

Title: `Fix the five places where the skills and the README disagree with TCW or are broken`

```markdown
# Fix the five places where the skills and the README disagree with TCW or are broken

Correct five places in the plugin's skills and the README that say something
different from what TCW does, or that do not render: D1 to D5 in TCW-197's
spec.

- **D1:** `skills/configure/references/jira.md`, `work.jira.inbox-query`, says
  `tcw work tickets list` offers every ticket the query matches. The code offers
  only the ones adopting would accept, as `docs/guide/jira.md` says.
- **D2:** three skills (`skills/configure/SKILL.md`,
  `skills/configure/references/projects.md`, `skills/work/SKILL.md`) each list
  where `tcw project provision` may place a clone, and two of them leave cases
  out. Cut each to one sentence that says to report the refusal, not retry, and
  offer the ways past it, linking to "Where a clone may be placed" in
  `docs/guide/multi-repo.md`.
- **D3:** `README.md` says Pi's git install adds Node.js packages "which support
  the TCW web app", which reads as if the web app needs Node.js. It does not.
- **D4:** two tables in `skills/configure/references/work.md` ("Binding kinds"
  and the hook variables) are split by a paragraph, so their last rows show as
  stray text.
- **D5:** `skills/work/references/commands.md` and `skills/work/SKILL.md` say an
  item's folder is `<date>-<words>` and that rename keeps "the words after the
  date". In Jira mode the folder starts with the ticket key.

## Why

- **Without it:** an agent following the skill and a person reading the guide
  are told different things about the same command, and two tables in the
  configuration reference do not render.
- **With it:** each of the five says one thing, and it is what TCW does.
- **Cost and risk:** a few short edits. Cutting text from a skill can drop
  something an agent relied on, so the implement round lists every removed
  sentence with where its fact now lives, and the eval cases for the changed
  skills are run before and after (three runs each, paid, asked first).
- **Alternatives:** fix only D1, D3 and D4 and leave the provisioning copies;
  that keeps three copies of a rule two of which are already incomplete.

## Origin

Child of TCW-197, split at its plan on 2026-12-11. The user chose TCW-197's
smaller scope on 2026-12-10.

## References

- TCW-197's spec: "Where the copies already disagree" (D1–D5), Design 4 (O7),
  AC-2, AC-9, AC-11; and its plan, "Child 1", for the steps.
- TCW-95: the same `inbox-query` sentence; if it has not landed, this item
  corrects the sentence and comments on TCW-95.
- TCW-94: the same folder-name mistake in a different file.
- TCW-195 and TCW-196: both name text inside the "Binding kinds" paragraph of
  `skills/configure/references/work.md`, which D4 moves.
```

#### Child 2

Title: `Write down who owns each kind of documentation fact, and add tests that refuse new copies`

```markdown
# Write down who owns each kind of documentation fact, and add tests that refuse new copies

Write the ownership rules of TCW-197's spec (Design 1 and 1a) into
`docs/development/documentation.md`, add the three guards of its Design 5, and
reword four documentation entries so that whoever next edits a guide, a skill
or the configuration reference links to a fact's owner instead of copying it.

- **The rules:** R1–R6 and R3x, the test for telling R3 from R3x, the defaults
  rule, the "one sentence and a link" rule, and the table of which side owns
  each section of the configuration reference.
- **Guard 1:** the link check in `tests/test_docs_describe_3_0.py` checks
  headings for links into every skill, agent definition and guide, not only the
  ones it owns today.
- **Guard 2:** a new test, `tests/test_one_owner_per_fact.py`, fails when a
  skill paragraph repeats most of the wording of a guide, README or other skill
  paragraph, with a short allowed list of today's known copies.
- **Guard 3:** the `Skill-Driven-Component`, `Guide-Topic-Change`,
  `Jira-Change` and `Configuration-Key-Change` entries in `.tcw/tcw-config.yaml`
  say to link rather than restate, and where the rules are.

## Why

- **Without it:** nothing stops a new copy, and the documentation entry for
  skills tells an agent to copy command options into them; the existing
  overlaps keep drifting.
- **With it:** close copies fail the suite, and the entries send each editor to
  the rules, so overlaps are brought into line as their sections are edited.
- **Cost and risk:** small. Changes no skill text, so no evals. The near-copy
  test catches only close wording; a reworded copy still needs review.
- **Alternatives:** generating skills from guides (rejected in the spec), or no
  guard (three of the five disagreements are copies that drifted unchecked).

## Origin

Child of TCW-197, split at its plan on 2026-12-11. The user chose TCW-197's
smaller scope on 2026-12-10.

Blocked by TCW-195, which creates `docs/development/documentation.md`.

## References

- TCW-197's spec: Design 1, 1a and 5, AC-5 to AC-8 and AC-12; and its plan,
  "Child 2", for the steps.
- `docs/work/TCW-197-…/resources/near_copy_scan.py`: the measurement the test
  is built from.
- TCW-195: the rules document, the folder map and its whole-repository link
  check.
```

## Child 1 — the disagreements

Every step is done in child 1's own worktree, and every proof command runs
there with the worktree's own Python.

**1.1 Make the worktree.** From the primary checkout:

```sh
git -C /Users/brian/Projects/TCW pull --ff-only
git -C /Users/brian/Projects/TCW worktree add .claude/worktrees/<child-1 key> -b <child-1 key>-fix-doc-disagreements
```

then, from the worktree's root, `python -m venv .venv` and
`.venv/bin/pip install -e '.[dev]'` (AGENTS.md, "Working in a git worktree").
Done when `.venv/bin/python -c "import tcw; print(tcw.__file__)"`, run from the
worktree's root, prints a path inside the worktree, and `.venv/bin/pytest -q`
passes there. Run `tcw` for this item's lifecycle from the worktree too
(`.venv/bin/tcw`), so the implement round is committed on the branch and
merges with the change.

**1.2 Record the "before" evals (AC-9). Paid: ask the user first.** Before any
edit, say to the user that this runs 4 cases × 3 runs = 12 Claude Code sessions
for "before" and 12 more for "after", and wait for a yes. The runner has no
option for running one arm only (`evals/run_evals.py` runs every arm of each
case), so call its `run_one` for the with-skill arm directly, from the
worktree's root:

```sh
for n in 1 2 3; do
  .venv/bin/python -c "
import sys; from pathlib import Path
from evals.run_evals import load_cases, run_one
cases = {c['id']: c for c in load_cases()}
for cid in ('B1', 'B2', 'B9', 'B11'):
    e = run_one(cases[cid], 'with-skill', Path(sys.argv[1]) / cid / 'with-skill')
    print(cid, e['exit_status'], e['num_turns'], e['isolation_problems'])
" eval-runs/197-before-$n
done
.venv/bin/python -m evals.grade eval-runs/197-before-1   # and -2, -3
```

Done when each of the 12 runs has a `timing.json` with no
`isolation_problems`, and the per-assertion pass counts (from each
`grading.json`) are copied into a table for the implement round. A capped run
is reported as capped, not as a failure. If the user says no, record that in
the implement round and AC-9 stays open for the user.

**1.3 D4: repair the two split tables** in
`skills/configure/references/work.md`.

- "Binding kinds" (`:232-243`): move the paragraph beginning "For
  `.tcw/tcw-config.yaml` and `.tcw/tcw-config.local.yaml`, "the folder of the
  file that declares it" …" (`:238-241`) to just after the `command` row, so the
  `generate`, `skill` and `command` rows rejoin the table. **Move it word for
  word**: TCW-195's stale-exception check matches the line naming
  `docs/lifecycle/planning-rules.md` by its text, and TCW-196 rewrites that
  line; rewording it here would break the one and collide with the other.
- The hook variables (`:306-320`): move the paragraph beginning "`TCW_SLUG`
  keeps the name slug" (`:315-318`) to just after the `TCW_REASON` row, so the
  `TCW_FORCED` and `TCW_REASON` rows rejoin the table.

Pad the two rejoined rows of each table to the column widths of the rows above
them. Done when this prints nothing (it reports a table row that follows a
non-table line without a separator row after it):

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

(Today it prints `skills/configure/references/work.md:241` and `:319`, and
nothing else.) No sentence is removed, so this step adds nothing to the
removed-sentence list.

**1.4 D5: the folder name.** `tcw work rename --help` says `new_name` is "the
new words after the date or key", and `docs/guide/work.md:436-437` says
rename keeps "its date (filesystem) or its ticket key (Jira)". Make four
places say the same:

- `skills/work/references/commands.md:54`, "The folder is `<date>-<words>`" →
  the folder is its date (filesystem) or its ticket key (Jira), then words;
- `skills/work/references/commands.md:20`, the rename row, "the words after
  the date" → "the words after the date or ticket key";
- `skills/work/references/commands.md:121`, "changes the words after the date,
  keeping the date" → "… after the date or ticket key, keeping it";
- `skills/work/SKILL.md:118`, "changes the words after the date" → "… after the
  date or ticket key".

The spec names only the first two; AC-2 ("no other skill, guide or README
states the fact differently") requires all four. Done when
`grep -rn "after the date\|<date>-<words>" skills docs/guide README.md agents`
finds only lines that also name the ticket key. Each changed sentence goes on the
removed-sentence list with "corrected; now true in Jira mode as well".

**1.5 D1: `work.jira.inbox-query`.** First run `tcw work show TCW-95`. If TCW-95
has landed and corrected `skills/configure/references/jira.md`, D1 is done:
record that and go to 1.6. Otherwise, in the `work.jira.inbox-query` entry
(`skills/configure/references/jira.md:81-88`), replace "With `inbox-query`, it
offers those and the tickets the query matches." with a sentence saying that
it also offers the tickets the query matches, but only those adopting would
accept: in this Jira project, at the inbox or request stage's status, not
already a TCW Item or another TCW project's, and with no folder already named
for the key. This is the key's exact rule (R3k), so it stays in the reference;
`tcw/work/jira/tickets.py:75-86` is what it is checked against. Then post on
TCW-95, with `tcw work comment TCW-95`: "TCW-197's child <key> corrected
`skills/configure/references/jira.md` to say what `inbox()` does today. What is
left here is whether the code should change." Done when the sentence names
each filter in `inbox()` and the comment is on TCW-95. The replaced sentence
goes on the removed-sentence list.

**1.6 D2 and O7: cut the three provisioning copies to one sentence each.**
The link target is `docs/guide/multi-repo.md#where-a-clone-may-be-placed`
(heading `### Where a clone may be placed`, `:516`), which lists the cases and
both ways past a refusal (`:565-577`).

- `skills/configure/SKILL.md:48-56`: keep "An item for another project is made
  in that project … the `work` skill covers it." and "Where a related project
  is missing, `tcw project provision` fetches it". Replace everything from
  ", but a manifest other than the active project's own two …" to the end of
  the paragraph with one sentence: where it may place the copy is limited, and
  when it refuses, report the refusal, do not retry, and offer the user the
  ways past it that [Where a clone may be placed](../../docs/guide/multi-repo.md#where-a-clone-may-be-placed)
  lists.
- `skills/configure/references/projects.md:195-207`, "Fetching a related
  project": keep the first two sentences (what a command says when a project is
  missing; provision clones what it can and never updates). Replace "A manifest
  other than the active project's own two may place a clone only …" through
  "… has the cases this sentence leaves out and the exit codes." with the same
  one sentence, linking `../../../docs/guide/multi-repo.md#where-a-clone-may-be-placed`.
- `skills/work/SKILL.md:148-166`, the exit 5 bullet: keep its text up to
  "`tcw project provision <id>` fetches it when a manifest entry gives its
  repository." Replace "Where the fetched copy may go is limited." through "…
  gives the cases this leaves out." with the same one sentence, linking
  `../../docs/guide/multi-repo.md#where-a-clone-may-be-placed`.

The sentence lists none of the cases (AC-2). Done when:

- `grep -n "hidden\|tcw-manifest.local.yaml\|home folder" skills/configure/SKILL.md skills/configure/references/projects.md skills/work/SKILL.md`
  finds nothing left of the placement rules (any other hit is read and
  justified in the round);
- `.venv/bin/pytest -q tests/test_docs_describe_3_0.py` passes, which checks
  the first two links and their anchor (both files are already in
  `owned_paths()`);
- the third link, which that test does not yet check, is checked by hand:
  `.venv/bin/python -c "import sys; sys.path[:0]=['tests','.']; import test_docs_describe_3_0 as t; print(t.link_problems('skills/work/SKILL.md', open('skills/work/SKILL.md').read()))"`
  prints `[]`.

Every removed sentence goes on the removed-sentence list, with
`docs/guide/multi-repo.md`, "Where a clone may be placed", as where its fact
lives; for each, name the bullet of that section that states it.

**1.7 D3: the README's Node.js sentence.** Replace `README.md:104-105` ("Git
installation also installs the repository's Node.js package dependencies, which
support the TCW web app; local-path installation uses the checkout directly.")
with wording that keeps both facts and removes the misreading: a git install
also installs the Node.js packages the repository lists, which are used only to
rebuild the web app from source; TCW itself, `tcw serve` included, needs no
Node.js; a local-path install uses the checkout directly. Done when the new
sentence agrees with `README.md:120-121` and
`skills/setup/references/install.md:77-80`, and
`grep -n -i "node" README.md skills/setup/references/install.md docs/guide/web-viewer.md`
shows no line saying TCW or `tcw serve` needs Node.js.

**1.8 Check that no new close copy was made.** Run the measurement script over
the worktree:

```sh
.venv/bin/python /Users/brian/Projects/TCW/docs/work/TCW-197-give-each-fact-in-the-guides-and-skills-one-owner-and-remove-the-copies/resources/near_copy_scan.py . 5 20 0.8 containment 2>/dev/null | grep -v "SKILL.md:[0-9]*  ~  skills/.*/SKILL.md"
```

Done when the only pairs it prints are the four of the spec's Problem section
(`work.md` hook paragraph, the "Web editing" note, `projects.md` manifests,
`stores.md` `state-file`), plus any whose line numbers simply moved. A new pair
means a new sentence copies a guide; reword it.

**1.9 Record the "after" evals (AC-9).** Same commands as 1.2, writing to
`eval-runs/197-after-$n`, under the yes already given. Done when the implement
round holds a table, per case and per assertion, of runs passed before and
after (out of three each), and after is at least before for each. If an
assertion passes fewer times after, read those transcripts, say in the round
whether the change caused it, and stop for the user before review.

**1.10 Write the implement round.** It holds: the removed-sentence list
(AC-11), one row per sentence removed or replaced in steps 1.4–1.6, each with
the file and line it was at, the sentence, and where the fact now lives (a
heading) or why it is no longer true; the eval table of 1.9; and the D1
outcome of 1.5. Done when every sentence `git diff main -- skills` shows as
removed has a row.

**1.11 Documentation Sync** — see the block below.

**1.12 Full suite.** From the worktree's root, `.venv/bin/pytest` (bare, as CI
runs it). Done when it passes. Then the item goes through review and qa as
usual, and is merged to `main` only after it is completed or the user asks.

## Child 2 — the rules and the guards

Starts after TCW-195 has landed on `main`. Paths below are those after
TCW-195: the lifecycle prompt files are at `.tcw/prompts/lifecycle/`, and
`docs/use-cases.md` is at `docs/development/use-cases.md`.

**2.1 Make the worktree**, as in 1.1, with branch
`<child-2 key>-documentation-ownership-guards`. Done when the import path is
inside the worktree and `.venv/bin/pytest -q` passes there.

**2.2 Read TCW-195's result.** Open `docs/development/documentation.md` and
note its headings, especially `## The folder map`, whose table TCW-195's test
parses. Open `tests/test_docs_describe_3_0.py` and note how `owned_paths()` now
names the lifecycle files. Done when the section to add in 2.3 has a heading
that is not `## The folder map` and comes after the map.

**2.3 Write the ownership rules (AC-12)** into
`docs/development/documentation.md`, as a new section `## Who owns each kind of
fact`, after the folder map. It holds, in plain language:

- the table R1–R6 with R3k and R3x, from spec Design 1, with the "Any other
  place holds" column;
- the test for R3 against R3x ("if changing a configuration key changes the
  behavior, the exact rules belong to the key reference");
- the defaults rule (a guide states no default value; it links to the key's
  heading);
- the "one sentence and a link" rule, including that the sentence states no
  default, error text, list of options or list of cases;
- the table of Design 1a, each row naming the reference section by its heading
  (not a line number);
- that the existing overlaps are brought into line when their section is next
  edited, and that a guide and a skill that both hold a fact are not a failure
  until then;
- a pointer to `tests/test_one_owner_per_fact.py`, and that it catches only
  close wording.

Do not put the new tables under `## The folder map`. Done when
`.venv/bin/pytest -q tests/test_documentation_layout.py` (TCW-195's test of the
map and the links) passes, and every link added resolves.

**2.4 Guard 1: widen `owned_paths()` (AC-5, AC-8).** In
`tests/test_docs_describe_3_0.py`, make `owned_paths()` hold, besides
everything it holds after TCW-195: every `*.md` under `skills/` (recursive),
every `*.md` under `agents/`, and every `*.md` in `docs/guide/`, dropping the
`web-viewer.md` exclusion. Update `test_the_scans_read_exactly_the_owned_documents`
to the new set, written out. Done when `.venv/bin/pytest -q
tests/test_docs_describe_3_0.py` passes. (On 2026-12-11 the three scans over
the widened set, 47 files, found no problem.)

**2.5 Guard 1's failure tests (AC-5).** Add two tests beside
`test_the_link_check_reports_a_missing_file`: `link_problems` called as
`skills/work/SKILL.md` on text linking `../../docs/guide/nowhere.md` reports
"no such file"; called on text linking
`../../docs/guide/multi-repo.md#no-such-heading` reports "no heading with that
anchor". Mutation check: temporarily remove `docs/guide/*.md` from
`owned_paths()` and confirm the second test fails because the anchor is no
longer checked; restore. Done when both pass and the mutation was seen to fail
for that reason (recorded in the implement round).

**2.6 Guard 2: write `tests/test_one_owner_per_fact.py` (AC-6).** Build it from
`resources/near_copy_scan.py`, with exactly the parameters of spec Design 5.2:

- files: every `*.md` under `skills/` (recursive), every `*.md` in
  `docs/guide/`, and `README.md`;
- paragraphs: split on blank lines, each list item its own paragraph; fenced
  code, table rows, headings and a leading YAML front-matter block left out;
  paragraphs under 20 words left out;
- normalization: lowercase, a Markdown link becomes its text, words are runs
  of `[a-z0-9_]`;
- measure: sets of 5-word runs, scored by shared runs over the smaller set;
- pairs: skill against guide, skill against README, skill against another
  skill file; never two paragraphs of one file, never two guide or README
  paragraphs;
- threshold 0.8.

**One difference from the script, on purpose:** the script skips any 5-word
run shared by more than 50 paragraphs (`if len(ids) > 50: continue`). Design 5.2
states no such limit and says every parameter is fixed there, so the test does
not skip them. Confirm it still runs well under 5 seconds without the skip.

Structure it as a function that takes `{path: text}` and returns the pairs at
or over the threshold, so the failure tests can feed it made-up text. The
failure message names both files and lines, and the score.

**The allowed list**, matched by text, not line number: each entry names two
files and a phrase each paragraph contains, and a reason.

- The "Version check" paragraph: any two `skills/*/SKILL.md` paragraphs that
  begin "**Version check.**". Reason: each skill must stand alone in every
  harness (`docs/lifecycle/harness.md`, at its post-TCW-195 path).
- `skills/configure/references/work.md` ("A **hook** is a `command` binding")
  and `docs/guide/configuration.md` (the same words);
- `skills/capabilities/SKILL.md` and `skills/taxonomy/SKILL.md` ("Web
  editing");
- `skills/configure/references/projects.md` and `docs/guide/multi-repo.md`
  (the `.tcw/tcw-manifest.local.yaml` list item);
- `skills/configure/references/stores.md` and
  `docs/guide/taxonomy-and-capabilities.md` (the `state-file` list item).

The last four carry the reason "not yet swept: removed when its section is
next edited". An allowed entry whose paragraphs no longer score 0.8 fails the
test, naming the entry to delete. Choose each phrase so it matches one
paragraph per file; the test fails if a phrase matches none.

Done when `.venv/bin/pytest -q tests/test_one_owner_per_fact.py` passes over
the real files.

**2.7 Guard 2's failure tests (AC-6).** In the same file, feeding made-up text
to the function: a skill paragraph copied from a guide paragraph is reported; a
skill paragraph copied from another skill is reported; a 30-word guide
paragraph wrapped inside a 90-word skill paragraph is reported (this is the
case the overlap measure exists for); an allowed pair whose text has been
reworded below the threshold is reported as stale; two paragraphs inside one
skill file are not reported; a guide paragraph against a README paragraph is
not reported. Mutation check: change the measure to plain Jaccard and confirm
the wrapped-copy test fails; restore. Done when all pass and the mutation was
seen to fail for that reason.

**2.8 Measure the run time.** Time the test over the real files (`.venv/bin/pytest
tests/test_one_owner_per_fact.py --durations=0`). Done when the implement round
records it and it is under 5 seconds. No timing assertion goes in the suite: a
slow CI machine would fail it for a reason unrelated to the documents.

**2.9 Guard 3: reword the four documentation entries (AC-7)** in
`.tcw/tcw-config.yaml`, keeping each `path` and `trigger` (so
`tests/test_repo_lifecycle.py`'s `DOCUMENTATION` set is unchanged):

- `Skill-Driven-Component`: replace "Always update the matching skill whenever
  the component it drives changes — its CLI surface, model/fields, lifecycle, or
  guardrails — so the skill never drifts from the tool." with: update the
  matching skill when what an agent must do changes (when to act, what to
  decide, in what order); for what a command or key is, link to its `--help`, a
  guide or the key reference rather than restating it.
- `Guide-Topic-Change`: add that the guide links to the key reference for a
  key's exact rules, default and the behavior it controls rather than
  restating them.
- `Jira-Change`: the same clause, since `docs/guide/jira.md` is outside
  `Guide-Topic-Change`.
- `Configuration-Key-Change`: add that the reference links to the topic guide
  for a concept rather than restating it.
- All four: name `docs/development/documentation.md` ("Who owns each kind of
  fact") as where the rules are, and say that a section already holding a copy
  is brought into line when it is edited.

Then in `tests/test_repo_lifecycle.py`, beside
`test_the_documentation_entries_are_those_of_design_6_4`, check one phrase of
each new clause, and that each of the four names
`docs/development/documentation.md`. Mutation check: delete one clause and
confirm its check fails. Done when `.venv/bin/pytest -q
tests/test_repo_lifecycle.py` passes, `.venv/bin/tcw validate` passes, and
`.venv/bin/tcw work docs` prints the new wording.

**2.10 Re-run guard 2 after child 1.** If child 1 merged to `main` after this
worktree was made, merge `main` into this branch and run
`.venv/bin/pytest -q tests/test_one_owner_per_fact.py` again. Done when it
passes on the merged tree.

**2.11 Documentation Sync** — see the block below.

**2.12 Full suite.** `.venv/bin/pytest` (bare). Done when it passes. Merge to
`main` only after completion or on the user's request.

## Documentation Sync

Evaluated against every entry `tcw work docs` prints. One block per child.

### Child 1

- `skills/<component>/SKILL.md` (Skill-Driven-Component): **fires**, and is
  the change itself (`skills/configure/SKILL.md`, `skills/work/SKILL.md`). No
  further edit.
- `skills/configure/references/<document>.md` (Configuration-Key-Change):
  **fires** for `work.jira.inbox-query`, whose description changes to say what
  the code does; the edit in 1.5 is the update. `work.md`'s table repair changes
  no key's meaning.
- `README.md` (Public-API): **fires**; 1.7 is the update. Nothing else in the
  README changes.
- `docs/release-notes/upcoming/<child-1 folder>.md` (Public-API): **write
  one**, under `## Fixes`: the configure skill now says correctly which Jira
  tickets `tcw work tickets list` offers; the README no longer suggests the
  web app needs Node.js; two tables in the configuration reference display
  correctly; the work skill describes a Jira item's folder name correctly.
  Plain language, no file paths beyond what a reader would recognize.
- `docs/changelogs/upcoming/<child-1 folder>.md` (Any-Code-Change): **write
  one**, under `## Fixed`: D1–D5 with the files changed, and that the
  provisioning rules in three skills became one sentence and a link to
  `docs/guide/multi-repo.md#where-a-clone-may-be-placed`.
- `docs/guide/jira.md` (Jira-Change): does not fire; nothing a command does to
  a ticket changes, and the guide was already right.
- `docs/guide/<topic>.md` (Guide-Topic-Change): does not fire; no guide
  changes.
- `examples/<setup>/README.md`: does not fire; no command or behavior changes.
- `docs/use-cases.md` (Project-Setup-Change): does not fire; behavior in no
  setup changes.

### Child 2

- `.tcw/tcw-config.yaml`'s entries themselves are the change of 2.9.
- `docs/development/documentation.md` (TCW-195's `Documentation-Layout-Change`
  entry): fires in the sense that 2.3 adds a section to it; no folder's purpose
  changes and no Markdown file is added, so the folder map does not change.
- `CONTRIBUTING.md` (TCW-195's `Contributor-Workflow-Change` entry): evaluate.
  If it has a section on writing documentation, add one sentence there pointing
  to "Who owns each kind of fact" and naming the near-copy test; if it has no
  such section, no change.
- `docs/changelogs/upcoming/<child-2 folder>.md` (Any-Code-Change): **write
  one**, under `## Internal`: the widened owned set of the link scans, the new
  near-copy test and its allowed list, the reworded documentation entries.
- `docs/release-notes/upcoming/` (Public-API): no entry; nothing a user sees
  changes.
- `README.md`, the guides, `docs/guide/jira.md`, the skills, the configuration
  reference, `examples/`, the use-cases document: do not fire; none changes.

## Verification

What the tests cannot check, and how each is checked instead:

- **That a removed sentence was not steering an agent.** The removed-sentence
  list (1.10) is checked by review against the files, row by row (AC-11). The
  evals (1.2, 1.9) are the second check. No eval case exercises a provisioning
  refusal, so for O7 the list is the only check; review reads the three new
  sentences against `multi-repo.md`'s "Where a clone may be placed".
- **That the eval runs measured this branch.** Each run's `timing.json` has no
  `isolation_problems`, and `evals.grade` exits 0 on that point.
- **That the repaired tables render.** QA opens
  `skills/configure/references/work.md` on GitHub (on the branch, or after
  merge) and sees the "Binding kinds" table with five rows and the hook
  variable table with eight.
- **That the links work for a reader.** QA follows the three new links to
  "Where a clone may be placed" on GitHub.
- **That the rules document matches Design 1 and 1a (AC-12).** The reviewer
  reads it against the spec; no test checks prose against prose.
- **No sample output added (AC-10).** Review reads the diff of both children
  for any new fenced block of `tcw` output in `README.md` or `docs/guide/`.
  None is planned.
- **Pi (spec risk R2).** Still assumed, not checked: Pi installs from a git
  clone of the whole repository (`README.md:96`), so `docs/guide/` is on disk
  beside the skills. Child 1 adds one new skill-to-guide link
  (`skills/work/SKILL.md`), and the configure skill already links into
  `docs/guide/`. Checking it needs Pi installed, which it is not on this
  machine; the QA plan already lists it as not tested.
- **AC-3** (no file added to or removed from `skills/configure/references/` or
  `docs/guide/`, no heading of the key reference changed): review runs
  `git diff --stat main` and `git diff main -- skills/configure/references | grep '^[-+]#'`,
  and `tests/test_configuration_text_home.py` passes unchanged.

## Self-review against the acceptance criteria

| AC | Covered by |
| -- | ---------- |
| AC-1 | dropped |
| AC-2 | D1: 1.5 · D2: 1.6 · D3: 1.7 · D4: 1.3 · D5: 1.4 |
| AC-3 | Verification, AC-3; no step adds, removes or renames a file or key-reference heading |
| AC-4 | dropped |
| AC-5 | 2.4, 2.5 |
| AC-6 | 2.6, 2.7, 2.8 |
| AC-7 | 2.9 |
| AC-8 | 2.4; `test_exit_code_tables.py` untouched; 1.12 and 2.12 run bare `pytest` |
| AC-9 | 1.2, 1.9 (child 1); child 2 changes no skill text |
| AC-10 | Verification |
| AC-11 | 1.10 |
| AC-12 | 2.3 |

Every step traces to one of these, except 1.1/2.1 (the worktree, required by
the implement stage), 2.2 (reading TCW-195's result before writing into its
file), 2.10 (the order between the children) and 1.8 (a cheap check that
child 1 adds no copy child 2's test would then refuse).

## Notes for the user

- **The spec under-lists D5.** It names `commands.md:54` and the rename row;
  `commands.md:121` and `skills/work/SKILL.md:118` say "the words after the
  date" too. AC-2 requires all four, so step 1.4 fixes them. The spec is not
  wrong enough to send back.
- **The eval runner cannot run one arm alone.** Step 1.2 calls `run_one`
  directly instead of changing the harness. If the user would rather have a
  `--arm` option on `evals/run_evals.py`, that is a separate change.
- **A test for split tables** (the check in 1.3) would stop D4's kind of
  breakage from coming back. The spec does not ask for it, so it is a proof
  command here, not a test. It could be added to child 2 if the user wants.
- **The near-copy script's hidden limit** (2.6) is left out of the test,
  because the spec says every parameter is fixed in Design 5.2.
