# Implement round 1 — Make the missing-parent end-to-end test pass every run

Branch `fix/TCW-246`, from `1d975b50e`. Answers no rejection: this is the first
round. Three reviewers read the code before this round was written. The first two
recommended a rejection, and what they found is fixed here. The third read
`2e408846e` and recommended accepting it; its small findings are answered
below.

## What was done

1. **Tests first.** `app.test.tsx`: one or more tests for each of criteria 1 to
   9, 12 to 15, 17 and 18; `work-forms.test.tsx`: criterion 16, which failed
   before its fix. Run against the old
   `app.tsx`, 12 failed. C1, C2 and C8 failed there only for the notice's new
   wording, and C9 passed, so each was proved by a mutation instead.
2. **The code**, D1 to D8 of the spec: `failures`, `readAxis`, `failedAnswer`,
   `newestRecords` and the notice in `app.tsx`; `opened` in `PropertiesForm`.
3. **Mutations.** Twenty behaviors were broken one at a time in scratch copies.
   Each turned red the test named for it: a board success clearing every
   failure (C2, C4, C8, C12); the notice in place of the page (C1, C4 to C8,
   C12); one axis's list dropping the other's (C4); the shown list standing in
   for the project's own (C5); a failed reread dropping the page (C12); the
   board's failure kept with no board (C13); an older board failure applied
   (C14); a save reporting limited suggestions (C6); an entry's Retry not
   reading it (C9); the notice's Retry skipping the page (C12); the failure
   drawn before the kept page (C12); the limit never cleared (C8); an overtaken
   list read applied, and a scope change that does not overtake one (C17); the
   notice always amber, always red, silent about the project's own list, or
   calling that failure a limit (C18); the kept page's line missing (C12); an
   entry's failure shown on every page (two older tests). The scope change one
   survived at first, and a test was added for it.
4. **End to end.** The fixture has a capability of its own. Two new tests: the
   form when the suggestions answer late, and the tree.
5. **Records and documents.** `tcw.capabilities/web`, the web viewer guide,
   UC-6, and this item's changelog and release note.

## Checks

On `2e408846e`, the last commit that changed behavior:

- Bare `pytest`: `10052 passed, 199 skipped in 1239.83s (0:20:39)`.
- End to end: the whole suite, 20 passed; `missing-parent.spec.ts` 20 times, 5
  passed each time. On main's build it failed 3 runs of 10.
- The QA plan's scenarios in a real browser: all passed.

On `7c1eef6bf`, which adds a code comment, a sentence of the guide and
TCW-249's folder, and whose built files are the same:

- `pnpm test`: 373 passed. `pnpm lint`, `pnpm typecheck` and
  `pnpm check:build`: exit 0.
- The Python tests that read the documents, the web app or the manifests: 2053
  passed, 3 skipped.
- `tcw validate`: 0 errors, 0 warnings.

## What the plan and the request got wrong

- The request guessed at a slow read of the project summary. The form is drawn
  only once the summary is read. The cause was two other reads sharing one
  error slot, and the error taking the page's place.
- The spec first offered suggestions by filtering the list shown. Under a
  project filter that list has none of the project's own entries (D3).
- The spec first said a failed read never removes a form, and left out an
  item's failed reread, which did (D7).
- D7 then made an older fault easy to reach: the properties form compared its
  draft with the item as last read, so a save could undo another writer's
  change unseen (D8).
- D1 first covered the board's and the project's reads only. A list read that
  a save started could still bring back an old failure, or an older scope's
  lists.
- The first QA plan had a step that cannot happen: the server refuses to save
  an entry without the parent. A revised plan replaces it.
- Four older tests recorded behavior this changes on purpose; the spec's Risks
  name them.

## The third review's small findings

- After a change to a scope that cannot be read, the tree keeps the entries of
  the scope before. The guide now says so.
- An out-of-date code comment is corrected.
- "Load the item again" followed by Edit, before the item is read, opens the
  form on the older item, and its save is refused once more. Left as it is:
  nobody's change is overwritten.

## Left for items of their own

- TCW-247: the page of one entry without the parent.
- TCW-248: `--scope up`, `down` and `all` without the parent.
- TCW-249: the browser's Back button, across a scope change, leaves the
  properties form open. Main does the same.
