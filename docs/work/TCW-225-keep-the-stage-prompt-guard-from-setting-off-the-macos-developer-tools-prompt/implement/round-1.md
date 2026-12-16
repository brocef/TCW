# Implement — round 1

Worked by hand in the worktree on branch `fix/TCW-225`, without
`tcw work advance`, because TCW's own tree was being changed; the session that
dispatched this work moves the ticket.

## What was done, step by step

**Step 1 — the tests, seen red.** Added nine tests (seven functions, one
parametrized over two folder shapes) to `tests/test_stage_prompt_guard.py`,
each building a PATH of stubs: a folder `apple/` holding a stub
`xcode-select` and a stub stand-in `python3` that writes `apple/dialog` when
run. Every test that must not run the stand-in calls one helper,
`_assert_no_dialog`. Run against the unchanged script: four failed, each with
`AssertionError: the macOS stand-in python3 was run` (criteria 1, 2, 3 and 7);
four passed (criteria 4, 5 and 6, which describe behaviour the unchanged
script already has).

**Step 2 — the fix.** `scripts/stage_prompt_guard.sh` gains
`apple_stand_in_without_python`: a candidate in the same folder as
`xcode-select` is skipped unless the folder `xcode-select -p` prints holds an
executable `usr/bin/python3` or `Contents/Developer/usr/bin/python3`. The loop
now captures each candidate's path with `command -v` and asks this before the
probe. The header comment says why. All 36 tests in the file pass.

Mutations, each applied alone and reverted (the script was compared with a
saved copy after each):

| Mutation | Red | Why |
| --- | --- | --- |
| the function always says "skip" | criteria 1–5 (6 tests) | no candidate runs, so the call is allowed (`JSONDecodeError` on empty output) instead of refused |
| folder comparison removed | criterion 5, plus 1–2 | `xcode-select-ran` exists: a Python outside the stand-in's folder was questioned, and a real Python was skipped |
| `Contents/Developer` alternative removed | criterion 4, Xcode-folder case | allowed instead of refused |
| `xcode-select -p` run before the `stage prompt` match | criteria 5 and 6 | `xcode-select-ran` exists for an unrelated call |

On this Mac, with `tcw` off PATH (`PATH=/usr/bin:/bin`) so the real
`/usr/bin/python3` stand-in is the candidate tried, the wrapper still refused
a shortening pipeline, in 0.08 s, and allowed `ls` with exit 0.

**Step 3 — the capability record.**
`docs/capabilities/plugin/refuse-a-shortened-stage-prompt/description.md`
gains one sentence: on a Mac the hook never opens the dialog, running the
stand-in only when the developer tools hold a Python. `tcw validate`: 0
errors, 0 warnings, 0 unresolved.

**Documentation.** Evaluated every entry in `tcw work docs`:
`docs/changelogs/upcoming/<folder>.md` (Fixed) and
`docs/release-notes/upcoming/<folder>.md` (Fixes) written;
`docs/development/use-cases.md` S-12 gains a requirement line naming the hook
and TCW-225. The others do not fire; `git grep python3 docs/guide skills`
found no guide or skill describing the hook's choice of Python. The three
Markdown files pass prettier (`--check`), run with the main checkout's
installed prettier because the worktree has no `node_modules`.

Commits: `17df9ba4` spec, `aa9cb272` plan, `1723686d` fix, tests and record,
`18e286d6` documentation.

## Test result

`.venv/bin/pytest -q -p no:cacheprovider`, bare, from the worktree root, run
after the last code commit:

```
9935 passed, 118 skipped in 1147.49s (0:19:07)
```

## What the plan or spec got wrong

- The plan said the "always skip" mutation would turn criterion 4 red. It
  did, but the mutation as applied makes the function skip *every*
  candidate, not only the stand-in, so it also turned criteria 1, 2, 3 and 5
  red. The plan's description of that mutation ("skips every stand-in") was
  narrower than what a one-line mutation can express; the result still shows
  criterion 4 depends on the check passing a stand-in backed by developer
  tools.
- The plan named `pnpm prettify`; the worktree has no `node_modules`, so the
  same prettier was run from the main checkout's install, on the three files
  only.
- Nothing in the spec was disproved. Its one unverified premise remains: the
  dialog itself was not seen, because this Mac has the developer tools and
  removing them was not allowed.

## Records changed

- `tcw.capabilities/plugin/refuse-a-shortened-stage-prompt` — description,
  as declared in `capabilities.yaml` under `changed:`.

## Rejections answered

None: this is the first round.
