# Implement round 1 — TCW-192

The work is on branch `impl-192`, in the worktree
`.claude/worktrees/impl-192`, made from `main` at `c21497fa`. It is not
merged. Commits, oldest first:

- `606c440d` read commands written after a $ prompt in the docs check
- `9d11ecb5` check the marked samples' convention and explain it in examples/README.md
- `e687858a` real samples from the examples in README.md
- `1240800a` real samples from the examples in docs/guide/cli.md
- `dd9336c1` real samples from the examples in docs/guide/configuration.md
- `9578daae` real samples from the examples in docs/guide/multi-repo.md
- `832d3eed` real samples from the examples in docs/guide/taxonomy-and-capabilities.md (and the vocabulary scan fix below)
- `6c86c88a` real samples from the examples in docs/guide/work.md
- `efda86e8` release notes and changelog entries

## What was done, by plan step

0. **Worktree.** Made with its own `.venv`; `import tcw` from a folder
   outside the worktree resolved to the worktree's `tcw/__init__.py`. Baseline
   bare `pytest` with `.venv/bin` first on `PATH`: 9104 passed, 115 skipped.
1. **`$ ` lines in the docs check** (`tests/test_documented_cli_surface.py`).
   In a fenced block that holds a line starting `$ `, only `$ ` lines are
   read, with the `$ ` dropped; other blocks read `tcw ` lines as before.
   Five cases added to `test_only_real_invocations_are_parsed`. With the new
   reading turned off, three of them failed, for the reasons they name: a
   `$ tcw` line not read (`[] == ['tcw work list --all']`), an output line
   read as a command (`["tcw work ta...is inherited"]`), and a piped command
   not read. Mutation check (criterion 7): an untracked
   `docs/guide/zz-scratch.md` holding `$ tcw work list --no-such-flag` made
   `test_documented_verbs_and_flags_exist` fail with
   ``docs/guide/zz-scratch.md documents a nonexistent CLI surface: `tcw work list --no-such-flag` — no such flag: --no-such-flag on tcw work list``;
   the file was deleted and the test passed again.
2. **The convention check** (`tests/test_doc_samples.py`, new) and the
   section "Samples in the guides" at the end of `examples/README.md`, stating
   rules 1 to 6 and what `<clone>` means. `test_examples_readme_explains_the_samples`
   failed before the section was written. Each of the four rule tests feeds a
   made-up text breaking one rule and asserts the exact problem line; three
   more tests show a well-formed sample, an indented one inside a list item
   and a `printf ... | tcw` command are accepted.
3. **The capture helper** was a script in the session's scratch folder,
   never in the repository. It copies the files git lists under
   `examples/<setup>/` into a fresh temporary folder, removes every `TCW_`
   variable and sets `TCW_NO_PERSONAL_CONFIG=1` and `PYTHONUNBUFFERED=1`, puts
   the worktree's `.venv/bin` first on `PATH`, runs each line with `sh -c`
   from the named project folder with an empty standard input and standard
   error joined to standard output, writes the copy's root as `<clone>`, and
   refuses output that still holds `/Users/`, `/home/`, `/private/`, `/tmp/`
   or `/var/`. Its F6 output matched a run by hand in a copy.
4. **to 9. The samples.** All 32 convert rows were captured (on 2026-12-11)
   and pasted whole, and the sentences introducing each now name the example
   project and link its setup's README. Each document's first sample whose
   output holds `<clone>` says what `<clone>` stands for. Writing samples say
   to run them in a copy, linking `examples/README.md#samples-in-the-guides`.
   Marker counts: README 3, `cli.md` 7, `configuration.md` 2, `multi-repo.md`
   6, `taxonomy-and-capabilities.md` 10, `work.md` 4, the other guides 0.
   A script compared every fenced block of `main` in `README.md` and
   `docs/guide/*.md` that is not a convert row (79 blocks, the 32 stays rows
   among them) against the branch: all 79 are byte for byte unchanged.
10. **Documentation entries** (`tcw work docs --json`, source `config`, 9
    entries):
    - `README.md` [Public-API]: fired; samples R2 to R4 and their sentences.
    - `docs/guide/<topic>.md` [Guide-Topic-Change]: fired; five guides.
    - `docs/guide/jira.md` [Jira-Change]: did not fire; unchanged.
    - `examples/<setup>/README.md` [Public-API]: fired for
      `examples/README.md` (new section); the setup READMEs are unchanged.
    - `docs/release-notes/upcoming/TCW-192-use-real-output-from-the-example-projects-in-the-readme-and-guides.md`
      [Public-API]: written, under `## Improvements`.
    - `docs/changelogs/upcoming/TCW-192-use-real-output-from-the-example-projects-in-the-readme-and-guides.md`
      [Any-Code-Change]: written, `## Changed` and `## Internal`.
    - `skills/<component>/SKILL.md`, `skills/configure/references/<document>.md`,
      `docs/use-cases.md`: did not fire; no component, key or setup changed.
11. **Checks run just now**, from the worktree root:
    - bare `pytest`, `.venv/bin` first on `PATH`: **9131 passed, 115 skipped**
      in 20 minutes 37 seconds.
    - `.venv/bin/tcw validate`: `0 errors, 0 warnings, 0 unresolved`.
    - `.venv/bin/pytest tests/test_upcoming_entries.py`: 13 passed, 4 skipped.
    - `git diff main` holds no added line with `/Users/`, `/home/`,
      `/private/` or `/tmp/` except the forbidden-folder list and the
      made-up `/Users/someone/x` in `tests/test_doc_samples.py`, and names
      no real person.

## The converted samples and their commands

Folders are under `examples/`. "As C1's set" means
`tcw -C ../shop-mobile capabilities set checkout/pay --status Partial --field "Gaps=Gift cards are not taken yet"`.
"Hide `recipes`" means `mkdir ../elsewhere` then `mv ../recipes ../elsewhere/`.
Every command is the plan's unless listed under deviations.

| # | Document | Folder | Commands (after any setup line) | Exit codes |
| - | -------- | ------ | -------------------------------- | ---------- |
| R2 | README.md | unary/bookshelf | `taxonomy add Donation` (stdin), `taxonomy add "Book Donations" --kind feature --vocab donation`, `taxonomy list` | 0 0 0 |
| R3 | README.md | unary/bookshelf | `capabilities add lending/request-a-book ... --status Missing` (stdin), `capabilities list --status Missing`, `capabilities set ... --status Supported` | 0 0 0 |
| R4 | README.md | unary/bookshelf | `work new "Accept donated books"` (stdin), `work advance 2026-12-10-email-a-reminder-before-a-loan-is-due`, `work list` | 0 0 0 |
| C1 | cli.md | complex/shop | C1's set, `capabilities show checkout/pay --scope down` | 0 0 |
| C2 | cli.md | complex/shop | `mv ../shop-mobile ../libraries/`, `work list --scope down` | 0 0 |
| C3 | cli.md | complex/shop | C1's set, `capabilities list --scope down --namespace checkout --json` | 0 0 |
| C4 | cli.md | complex/shop | C1's set, same with `--project shop-mobile` | 0 0 |
| C5 | cli.md | simple-inheritance/recipes-mobile | hide `recipes`, `capabilities list --json` | 0 0 0 |
| C6 | cli.md | unary/bookshelf | `work new` and `work comment bookshelf.work/2026-12-10-search-by-author`, both from stdin | 0 0 |
| C7 | cli.md | unary/bookshelf | `work new "Send the notice by email" --parent 2026-12-10-reserve-a-book` (stdin) | 0 |
| F4 | configuration.md | simple-inheritance/recipes-mobile | hide `recipes`, `work tags list` | 0 0 7 |
| F6 | configuration.md | unary/bookshelf | `work docs`, `work docs --json` | 0 0 |
| M2 | multi-repo.md | complex/shop | `project info` | 0 |
| M5 | multi-repo.md | simple-inheritance/recipes-mobile | `cp -R ../recipes ../recipes-copy`, `capabilities list` | 0 1 |
| M6 | multi-repo.md | simple-inheritance/recipes-mobile | hide `recipes`, `taxonomy list` | 0 0 0 |
| M7 | multi-repo.md | simple-inheritance/recipes-mobile | hide `recipes`, `work tags list` | 0 0 7 |
| M9 | multi-repo.md | complex/shop-web | `work edit shop.work/2026-12-10-launch-the-new-storefront --priority high` | 3 |
| M10 | multi-repo.md | complex/shop-web | `-C tcw://shop.path/ work edit ... --priority high`, `-C ../shop-mobile work new "Show the order total" --parent shop.work/...` (stdin) | 0 0 |
| T1 | taxonomy-and-capabilities.md | unary/bookshelf | six `taxonomy add` forms, `list`, `list --scope up`, `show loan/due-date`, `search shelf`, `path` | all 0 |
| T2 | taxonomy-and-capabilities.md | unary/bookshelf | `taxonomy add Fine --label area=lending` (stdin), two `taxonomy set shelf --label`, `taxonomy list --label area=lending` | all 0 |
| T3 | taxonomy-and-capabilities.md | unary/bookshelf | the twelve commands of the plan | all 0 |
| T5 | taxonomy-and-capabilities.md | unary/bookshelf | `taxonomy rename loan/due-date return-date`, `capabilities move lending/fines --into catalogue` | 0 0 |
| T6 | taxonomy-and-capabilities.md | simple-inheritance/recipes-mobile | `capabilities show recipes/add-a-recipe` | 0 |
| T7 | taxonomy-and-capabilities.md | simple-inheritance/recipes-mobile | `capabilities reset recipes/add-a-recipe`, `capabilities show recipes/add-a-recipe --scope up` | 0 0 |
| T8 | taxonomy-and-capabilities.md | simple-inheritance/recipes-mobile | `-C ../recipes capabilities rm recipes/view-a-recipe`, `validate` | 0 1 |
| T9 | taxonomy-and-capabilities.md | complex/shop | `capabilities rm checkout/pay`, `capabilities list --scope up` | 0 0 |
| T10 | taxonomy-and-capabilities.md | complex/shop | C1's set, `capabilities list --scope down`, `capabilities list --scope down --namespace checkout --json` | 0 0 0 |
| T11 | taxonomy-and-capabilities.md | complex/shop | C1's set, `capabilities show checkout/pay --scope down` | 0 0 |
| W3 | work.md | unary/bookshelf | `work advance 2026-12-10-show-a-book-s-shelf-on-its-page --to completed --force --reason "..."`, `work show` of it | 0 0 |
| W4 | work.md | unary/bookshelf | `work new ... --priority high --tag feature` (stdin), `work new "Skip closed days" --parent 2026-12-10-reserve-a-book` (stdin), `work list --stage review --tag feature`, `work show` and `work edit ... --assignee robin --effort medium` of `bookshelf.work/2026-12-10-search-by-author` | all 0 |
| W5 | work.md | unary/bookshelf | `work rename 2026-12-10-reserve-a-book hold-a-book` | 0 |
| W6 | work.md | simple-inheritance/recipes-mobile | `work tags rm bug` | 3 |

The exit codes the introducing text states (M5 1, M9 3, F4 and M7 7, T8 1,
W6 3) are the ones above.

**Blocks left as they were:** every stays row of the spec's Design 2 (R1, C8,
C9, F1, F2, F3, F5, J1 to J7, L1, L2, M1, M3, M4, M8, M11 to M15, T4, T12, V1
to V3, W1, W2), for the reasons the spec gives. No convert row had to be
left.

## What the plan or spec got wrong

- **T5's term path.** The plan's `tcw taxonomy rename due-date return-date`
  exits 4, `no such term: due-date`: the term's path is `loan/due-date`.
  Used `tcw taxonomy rename loan/due-date return-date`. Neither rename
  printed any "not rewritten" line, so no other term or capability was
  needed.
- **Design 5, check 3 as worded** ("at least one line starting `$ tcw `")
  would refuse C6 and C7, whose every command takes its text from
  `printf '...' |` as rule 3 requires. The check is "at least one `$ ` line
  that runs `tcw`": one starting `$ tcw ` or piping into `tcw `. The plan's
  Step 1 likewise kept only `$ ` lines starting `tcw `, which would have left
  every piped command unchecked; `_invocations` drops a leading
  `... |` before `tcw ` in a `$ ` line.
- **A file outside criterion 10's list changed: `tests/doc_vocabulary.py`.**
  T9's real warning, `warning: capabilities checkout/pay: 'company' and
  'payments' ...`, was reported by `test_no_owned_document_uses_2x_vocabulary`
  as the removed command `capabilities check`, a substring match. The removed
  command names in that pattern (`stage gate`, `stage validate`,
  `taxonomy init`, `capabilities init`, `taxonomy check`,
  `capabilities check`) now match as whole words. Two tests added in
  `tests/test_docs_describe_3_0.py`: the old command is still found, and the
  path is not; the second failed with the old pattern. The rest of the
  vocabulary scan's users (`test_doc_vocabulary.py`,
  `test_migration_guide_4_0.py`, `test_configuration_text_home.py`,
  `test_shipped_text.py`) pass.
- **Indented blocks are not read by the CLI-surface check.** Its `FENCE`
  matches only fences at the start of a line, so the four samples inside list
  items (C2, M6, M7, W6) are, as before this item, not checked for
  nonexistent verbs or flags. Widening `FENCE` to indented fences was tried
  and made `tests/test_migration_guide_4_0.py::test_the_names_search_finds_no_current_command`
  fail (it read an indented output line of the migration guide as a
  command), so it was undone. `tests/test_doc_samples.py` does check those
  four blocks' convention. Their commands (`work list --scope down`,
  `taxonomy list`, `work tags list`, `work tags rm bug`) are covered
  elsewhere in the guides.
- **T10** adds `--namespace checkout` to the `--json` listing, as the plan
  says, to keep it short; the plain `list --scope down` is whole. The old
  block's `show --scope down` is T11's sample, as the plan says.
- **F4's surrounding prose.** The remedies after F4 ("`tcw project provision
  lib` ... as the message says") describe a parent that a manifest lists;
  the real message, for a parent no manifest lists, says to add it to a
  manifest, which is the second remedy. The remedies were left alone, as
  Design 3 limits changes to the introducing sentences (TCW-41).
- **Spec Notes, C5's `partial`.** The real output marks every one of
  `recipes-mobile`'s records `"partial": true`, the two overrides and its
  own `mobile/cook-offline`, and names the overrides from their paths ("Add A
  Recipe", "View A Recipe", status `null` for the second). The guide's
  existing text on `partial` ("a record of this project read from its own
  declaration alone because what it inherits could not be read") fits that
  output; no wording changed.

## Found in TCW itself (not changed here)

- `tcw taxonomy rename`, `tcw capabilities move` and `tcw work rename` print
  `references in other projects are not rewritten; ... pass on the
  identifiers above` on standard error **before** the `old -> new`
  identifiers on standard output (T5, W5, with unbuffered output). In a
  terminal the identifiers appear below the sentence that calls them
  "above".
- The `…` at the end of M9's refusal and the `…or take a photo` line in T6 are what
  `tcw` printed (the second is the text of the example's
  `resources/camera.md`); no marked block shortens anything.

## Records

No taxonomy or capability record changed; `capabilities.yaml` declares no
changes, as the spec says.

## Rejections answered

None: this is the first round.

## Not done here

Merging, the rebase onto TCW-195 if it lands first, and re-capturing after
any rebase that changes command output are left for after review and qa, as
the plan's merge section says. The worktree is left in place.
