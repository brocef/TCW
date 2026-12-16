# Plan — Keep the stage prompt guard from setting off the macOS developer tools prompt

Three steps, then the documentation block. Bare `pytest` is green at every
commit boundary: the failing tests and the fix that turns them green land in
one commit, after the tests have been seen red on their own.

Worked by hand, not with `tcw work advance`, because this session changes
TCW's own tree; the session that dispatched it moves the ticket.

## Step 1 — the tests, seen red

**Changes:** `tests/test_stage_prompt_guard.py`.

Add, after the existing PATH-of-stubs tests and reusing `_tools_only_path`,
`wrapper`, `bash`, `assert_refused` and `assert_allowed`:

- A helper `_mac(tmp_path, developer_dir)` that makes a folder `apple/` holding
  a stub `xcode-select` and a stub `python3` (the stand-in). The stub
  `xcode-select` touches `apple/xcode-select-ran`; then, when `developer_dir`
  is `None`, prints an error and exits 2, and otherwise prints
  `developer_dir` and exits 0. The stub stand-in touches `apple/dialog` and
  exits 1. It returns the folder.
- One assertion helper, `_assert_no_dialog(apple)`, asserting
  `apple/dialog` does not exist: every test for criteria 1–3, 5 and 7 calls
  it, so a test that skips it shows in the diff.
- A helper `_real(tmp_path, name)` making a folder `real/` with `name`
  linking to `sys.executable`.

The tests, one per criterion in the spec:

1. `test_the_mac_stand_in_is_not_run_without_developer_tools` — `developer_dir`
   `None`; PATH `apple, real(python), tools`; refused, no dialog.
2. `test_the_mac_stand_in_is_not_run_when_the_developer_folder_has_no_python`
   — `developer_dir` an existing empty folder; same PATH; refused, no dialog.
3. `test_tcws_own_python_is_not_run_when_it_is_the_mac_stand_in` — no
   developer tools; a stub `tcw` in a folder `bin/` whose first line is
   `#!<apple>/python3`; PATH `bin, apple, real(python), tools`; refused, no
   dialog.
4. `test_the_mac_stand_in_is_used_when_the_developer_tools_hold_a_python`,
   parametrized over the two folder shapes (`usr/bin/python3` and
   `Contents/Developer/usr/bin/python3`, each an executable empty file): the
   stand-in replaced by a link to `sys.executable`; PATH `apple, tools`;
   refused.
5. `test_a_python_outside_the_mac_stand_ins_folder_is_used` — no developer
   tools; PATH `real(python3), apple, tools`, so the real `python3` is found
   first and the stand-in is on PATH behind it: refused, no dialog, and
   `xcode-select-ran` absent, showing that a Python outside the stand-in's
   folder is never questioned.
6. `test_an_unrelated_call_does_not_ask_xcode_select` — input `ls -la`;
   allowed, and `apple/xcode-select-ran` absent.
7. `test_the_call_is_allowed_when_only_the_mac_stand_in_is_there` — no
   developer tools; PATH `apple, tools`; allowed, no dialog.

Criterion 8 is the existing wrapper tests, unchanged.

**Done when:** run against the unchanged script, tests 1, 2, 3 and 7 fail
**because the dialog marker exists** (read the failure message, not only the
count), and tests 4, 5 and 6 pass. For 4, 5 and 6, which pass before the fix,
the mutation check is in step 2.

## Step 2 — the fix

**Changes:** `scripts/stage_prompt_guard.sh`.

Add a function `apple_stand_in_without_python <path>` that returns success
(meaning "skip this one") only when: `command -v xcode-select` finds an
absolute path; the candidate's folder (`${path%/*}`) equals that path's
folder; and the active developer directory from `xcode-select -p` (run with
standard input from `/dev/null`, errors discarded) does not hold an executable
`usr/bin/python3` or `Contents/Developer/usr/bin/python3`, or `xcode-select
-p` fails. In the candidate loop, replace
`command -v "$cand" >/dev/null 2>&1 || continue` with capturing the path and
then `apple_stand_in_without_python "$path" && continue`, before the probe.
Extend the comment at the top of the script with one paragraph saying why.

**Done when:** all seven new tests and the whole file pass; and each of these
mutations, applied one at a time and then reverted, turns the named test red
for the reason named:

- the function always returns success (skips every stand-in): test 4 red,
  because the call is allowed rather than refused;
- the folder comparison removed, so every candidate is questioned: test 5 red,
  because `xcode-select-ran` exists;
- the `Contents/Developer` alternative removed: test 4's Xcode-folder case
  red;
- the check moved above the `stage prompt` match: test 6 red, because
  `xcode-select-ran` exists.

## Step 3 — the capability record

**Changes:** `docs/capabilities/plugin/refuse-a-shortened-stage-prompt/description.md`.

After the sentence about the Windows stand-in, add: "On a Mac it does not run
Apple's stand-in `python3` (the one beside `xcode-select`) unless the active
developer tools hold a Python, so it never opens the dialog offering to
install them." Word it per `tcw capabilities procedure create` and check it
against the rest of the description.

**Done when:** `.venv/bin/tcw validate` reports 0 errors.

Commit steps 1–3 together: "TCW-225: the stage prompt guard no longer runs
macOS's stand-in python3 without developer tools".

## Documentation Sync

Evaluated against `tcw work docs`:

- `docs/changelogs/upcoming/TCW-225-keep-the-stage-prompt-guard-from-setting-off-the-macos-developer-tools-prompt.md`
  — **[Any-Code-Change] fires.** A `## Fixed` entry.
- `docs/release-notes/upcoming/TCW-225-keep-the-stage-prompt-guard-from-setting-off-the-macos-developer-tools-prompt.md`
  — **[Public-API] fires**: the plugin's hook behaves differently for users on
  a Mac. A short "Fixed" note, written as the folder's README says.
- `docs/development/use-cases.md` — **[Project-Setup-Change] fires** (S-12,
  macOS). Add a requirement line under S-12 naming the hook and TCW-225.
- `README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
  `docs/guide/jira.md`, `docs/guide/<topic>.md`, `examples/*/README.md`,
  `skills/*/SKILL.md`, `skills/configure/references/*.md` — do not fire:
  no installation step, contributor workflow, file layout, Jira behaviour,
  guide topic, example, agent procedure or configuration key changes. Check
  with `git grep -n "python3" docs/guide skills` that no guide describes the
  hook's choice of Python; if one does, it is brought into line here.

Then `pnpm prettify` on the Markdown touched outside `docs/work/`, `skills/`
and `tcw/work/` (the changelog, release note and use-cases files).

## Verification

- The whole suite as CI runs it: bare `.venv/bin/pytest -q -p no:cacheprovider`
  from the worktree root, in the background.
- `.venv/bin/tcw validate`.
- On this Mac, with its real `/usr/bin/python3` and Xcode, the wrapper run
  directly with this machine's PATH still refuses a shortening pipeline:
  `printf '%s' '<hook input>' | sh scripts/stage_prompt_guard.sh` with `tcw`
  removed from PATH, so that the stand-in is the candidate tried.
- **Cannot be verified here:** the dialog itself on a Mac without developer
  tools. The tests model it with stubs; a Mac without the Command Line Tools
  is needed to watch it, and is for qa if one is available.
