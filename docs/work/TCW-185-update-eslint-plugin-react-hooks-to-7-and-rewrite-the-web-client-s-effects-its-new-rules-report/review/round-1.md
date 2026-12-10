---
verdict: accepted
judges: 1
---

# Review round 1

The review was done by a separate, read-only reviewer agent, which did not
write the code. This round was written from its recommendation, by the session
that wrote the code.

## Before the verdict

- **Test suite, run the way CI runs it.**
  - Bare `pytest` at b89676f0 gave `8750 passed, 115 skipped`. Since then,
    only this item's spec and implement round have changed
    (`git diff --stat b89676f0 HEAD`).
  - CI on PR #87 passed for `pytest (3.11)`, `pytest (3.14)` and `web-build`.
- **documentation-sync.** Each entry from `tcw work docs` was evaluated:
  - The changelog entry (Fixed and Internal) is present.
  - The release note is present.
  - `docs/guide/web-viewer.md` is updated for Back and Forward with unsaved
    work.
  - README, the Jira guide, skills, configure references and use-cases were
    correctly not fired: no command, setting, skill-driven component or setup
    changed.

## Acceptance criteria

1. **Met.** `package.json` moves `eslint-plugin-react-hooks` from 5.2.0 to
   7.1.1, and the lockfile matches. `eslint.config.mjs` is unchanged; it
   spreads the recommended rules.
2. **Met.** `pnpm lint` exits 0 with `--max-warnings 0`.
3. **Met.** The `git grep` for disable comments naming `set-state-in-effect`,
   `refs` or `set-state-in-render` prints nothing. The only disables left are
   `exhaustive-deps`, and each was already on main.
4. **Met.** `pnpm exec tsc --noEmit` exits 0, and `pnpm test` passes 312 of
   312.
5. **Met.** Tests 5.1–5.7 are present and pass. The reviewer ran HEAD's tests
   against main's source:
   - 5.1, 5.3 and 5.5 fail there, and no other test does.
   - 5.2, 5.4, 5.6 and 5.7 pass there.
   - The spec words 5.2(b) as "a term", but the test uses another project's
     capability. That is the only case the criterion can describe, because a
     failed read of a listed entry goes to the list's error line, not the
     page.
6. **Met.** `pnpm check:build` exits 0, and the fresh build matches the
   committed bundle.
7. **Met.** CI passes on PR #87.

## Capability records

`capabilities.yaml` declares nothing new, changed or removed. That is correct:
the change is in the browser client's own state handling, and no record
describes it.

## Carried to qa

The plan's hand check in real Chrome is not an acceptance criterion, so it is
not a reason to reject. It is a required qa step: with unsaved work, Back
refused and Back accepted, under `tcw serve`, which uses
`createBrowserRouter`. The spec names the risk: the memory router the tests
use may treat a held Back differently from the real browser's.
