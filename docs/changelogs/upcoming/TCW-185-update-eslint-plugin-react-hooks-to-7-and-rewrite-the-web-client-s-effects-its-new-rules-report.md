## Fixed

- Web viewer: refusing to leave unsaved changes with the browser's Back or
  Forward button no longer overwrites the history entry the browser moved to.
  The move is now held before it happens with react-router's `useBlocker`
  (only for history moves, `POP`, with unsaved work), and the new path is
  adopted while rendering instead of in an effect.
- Web viewer: a file view no longer draws the previous file's text for a frame
  when another round is chosen; `FileView` is keyed on the file's path and
  revision.
- Web viewer: a project or list read the scope has moved past no longer
  replaces the newer one; the loading effects drop a superseded answer.
- Web viewer: a parent row in the taxonomy or capabilities tree is no longer
  drawn collapsed for a frame before it opens the first time.

## Internal

- `eslint-plugin-react-hooks` moves from 5.2.0 to 7.1.1 (Dependabot PR #53),
  with its recommended rules on as shipped. The places its new rules
  `set-state-in-effect` and `refs` reported are rewritten rather than
  suppressed: the detail panes keep each answer with the key of the page it
  was read for (`TAnswer`, `pageKey`) and work out what to show while
  rendering; the list loaders are split into readers and appliers; resets
  that belonged to a Retry move into its click handler; and
  `DeclarationSection` and `FileView` are keyed so a new input starts fresh.
- The app tests render `App` on `createMemoryRouter` with `RouterProvider`,
  as `main.tsx` does, since `useBlocker` needs a data router.
