# Plan — Update eslint-plugin-react-hooks to 7 and rewrite the web client's effects its new rules report

The plugin is already at 7.1.1 in `package.json` and `pnpm-lock.yaml` on the
branch `deps/react-hooks-7`. `pnpm lint` stays red until step 8; every other
check (`pnpm exec tsc --noEmit`, `pnpm test`) passes after each step. Run lint
per file as each step finishes, with
`pnpm exec eslint <file> --max-warnings 0`, to see that step's reports go.

All paths are under `web/client/src/ui/` unless given in full. Design numbers
(D1-D10) and criteria (1-7) are the spec's.

## Steps

### 1. The leaf components (D8, D9, D10)

- `work-document-tabs.tsx`: delete the effect at line 43 (D8). Key both
  `<FileView>` render sites (lines 186 and 311) on `file.path` and
  `file.revision`, and move `setLoaded({})` from the effect into the Retry
  click handler (line 365) (D9).
- `work-forms.tsx` (`TicketsView`): move `setError("")` from the effect into
  the Retry click handler (line 712) (D10).
- `work-document-tabs.test.tsx`: add criterion 5.1 — `WorkDocumentTabs` on a
  rounds stage with the first round's file read, choose the second round
  with its read pending, and assert the first render shows
  `Loading <second path>...` and not the first file's text.

Done when: the new test fails against the old code (check by stashing the
component change) and passes after; `pnpm test` passes; eslint on the two
files reports nothing.

### 2. `DeclarationSection` (D6)

- `app.tsx:1600`: add `key={folder}` to `<DeclarationSection>` (the same
  expression its `folder` prop gets).
- `declaration-form.tsx`: move `setError("")` from the effect into `reload`.

Done when: `declaration-form.test.tsx` and `pnpm test` pass; eslint on
`declaration-form.tsx` reports nothing.

### 3. `reference-input.tsx` (D7)

Stop clearing in the effect; show remote suggestions only while the field is
searching.

Done when: `reference-input.test.tsx` passes unchanged; eslint on the file
reports nothing.

### 4. The route seed (D1) and the tree (D5), in `app.tsx`

- D1: replace `initialRoute` with lazy `useState` initializers.
- D5: work out the unseen parent paths during render (memoized on `axis`,
  `seenPaths` and `tree.nodes`) and set `seenPaths` and `expanded` during
  render when there are any; delete the effect.

Done when: `pnpm test` passes; eslint on `app.tsx` no longer reports lines
145, 146 or 764.

### 5. The loaders (D2), in `app.tsx`

- Split `loadProject`, `loadRecords` and `loadBoard` into readers that return
  data and appliers that set state; keep `load` and `reloadBoard` as their
  composition for the event-handler callers.
- Rewrite the two effects at lines 384-389 to call the readers and apply in
  callbacks, with a `stale` flag set by the cleanup.
- `app.test.tsx`: add criterion 5.5 — hold the first `/api/taxonomy` answer,
  change the scope, answer the second read, then release the first; assert
  the list shows the second answer.

Done when: the new test fails before the change and passes after;
`pnpm test` passes; eslint no longer reports lines 385 and 388.

### 6. The test harness's router

`app.test.tsx`: `renderApp` and the test at line 1167 render
`createMemoryRouter([{ path: "*", Component: App }], { initialEntries,
initialIndex })` with `RouterProvider`, and `Where` moves inside the route
(render it from a wrapper component that renders `App` and `Where`). No
behavior changes yet.

Done when: `pnpm test` passes with the old effect still in place, so the
harness change is proven apart from D3.

### 7. Back and forward (D3), then the detail panes (D4), in `app.tsx`

The riskiest step, isolated: the harness it needs exists (step 6) and the
loaders are already compliant (step 5).

- D3: add `shownPath` and adopt a new path during render; add the `useBlocker`
  for `POP` with unsaved work and its effect calling `blocker.proceed()` or
  `blocker.reset()`; delete the route effect.
- `app.test.tsx`: add criteria 5.3 and 5.4 (unsaved comment, Browser back,
  confirm refused then accepted). Build D3 so TCW-122's later fix can go in
  the same path-adoption block.
- Run `pnpm test`; then add criterion 5.2's two tests (a term failing then
  succeeding on a scope change; a work item read, then failing on the reread
  after a save) and confirm they pass against the current effects, since
  today's code behaves correctly there and the tests guard D4 against
  breaking it.
- D4: `detailPage` (always including the axis), one slot per axis
  (`workAnswer`, `recordAnswer`, each `{ page, detail }` or
  `{ page, message }`), the derived `workDetail`, `detail`, `detailError` and
  `loadingDetail`; rewrite the two detail effects keeping their dependency
  lists exactly as they are; keep the `listed` failure path setting
  `loadError`; drop the now-redundant `setDetail(null)` and
  `setWorkDetail(null)` calls.

Done when: 5.3 and 5.4 fail before D3 and pass after; 5.2 passes before
and after D4; `pnpm test` passes after D3 and again after D4; eslint on
`app.tsx` reports nothing.

### 8. Whole-tree checks and the bundle

- `pnpm lint`, `pnpm exec tsc --noEmit`, `pnpm test` (criteria 2, 4).
- `git grep -nE "eslint-disable.*react-hooks/(set-state-in-effect|refs|set-state-in-render)" web`
  prints nothing (criterion 3); `eslint.config.mjs` is unchanged (criterion 1).
- `pnpm build`, commit `tcw/serve/dist`, then `pnpm check:build` (criterion 6).
- Bare `pytest` (no Python changes, but CI runs it; criterion 7).

### 9. Documentation Sync

Each entry from `tcw work docs`, evaluated:

| Entry                                                                  | Fires?                                  | Action                                                                                                                                                                                                                                                                                                   |
| ---------------------------------------------------------------------- | --------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `docs/changelogs/upcoming/<folder>.md` [Any-Code-Change]               | Yes                                     | Write `TCW-185-update-eslint-plugin-react-hooks-to-7-and-rewrite-the-web-client-s-effects-its-new-rules-report.md`: `## Fixed` (the stale frames, the missing stale guard, back with unsaved work overwriting history) and `## Internal` (the plugin update, the keyed-answer pattern, the test router). |
| `docs/release-notes/upcoming/<folder>.md` [Public-API]                 | Yes: a user sees the back-button change | Write the same-named file per that folder's README: the web viewer no longer flashes the previous file's text when another round is chosen, and refusing to leave unsaved work with the back button keeps your history.                                                                                  |
| `README.md` [Public-API]                                               | No                                      | Installation and what each part is for are unchanged.                                                                                                                                                                                                                                                    |
| `docs/guide/jira.md` [Jira-Change]                                     | No                                      | Nothing a command does to a ticket changes.                                                                                                                                                                                                                                                              |
| `docs/guide/<topic>.md` [Guide-Topic-Change]                           | No                                      | No setting, file or command changes; check `docs/guide/` for a page describing the web viewer's unsaved-work prompt and update it if one exists.                                                                                                                                                         |
| `skills/<component>/SKILL.md` [Skill-Driven-Component]                 | No                                      | No CLI, model or lifecycle change.                                                                                                                                                                                                                                                                       |
| `skills/configure/references/<document>.md` [Configuration-Key-Change] | No                                      | No configuration key changes.                                                                                                                                                                                                                                                                            |
| `docs/use-cases.md` [Project-Setup-Change]                             | No                                      | No setup behaves differently (spec, Use cases).                                                                                                                                                                                                                                                          |

## Verification

What the tests cannot check, done by hand in the dedicated Claude Chrome
profile against `tcw serve` from this checkout after step 8, following the QA
plan's five scenarios. Scenario 3 matters most: vitest runs a memory router,
and only a real browser shows what `useBlocker` does to the browser's own
history on a refused back.

## Review

Multi-review before merge, as the request requires: the
`adversarial-code-reviewer` agent, Codex (`codex exec`, read-only, `-o` file,
bounded questions), and `bllm` in slices of one concern each (D2, D3, D4, and
the leaf components). Findings verified against the code, and the merge waits
until the reviewers agree.
