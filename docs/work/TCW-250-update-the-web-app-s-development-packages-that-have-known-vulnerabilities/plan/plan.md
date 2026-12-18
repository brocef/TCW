# Plan — Update the web app's development packages that have known vulnerabilities

Implements `../spec/spec.md`, Design 1 to 4. One agent, in order.

## Steps

1. **Package versions.** `package.json`: `vite` 7.3.8, `vitest` 5.0.5, the
   `minimatch` override `^11.0.10`. `pnpm-lock.yaml`: lock the versions of
   Design 2 and 3 by adding overrides for them, running
   `pnpm install --lockfile-only`, removing those overrides and running it
   again, which keeps the locked versions. Proved by `pnpm audit` (criterion
   1), `pnpm install --frozen-lockfile` (2), and by asking npm for the date of
   each version that is new in the lock file (5).
2. **The built page.** `pnpm build`; commit `tcw/serve/dist` if it differs.
   Proved by `pnpm check:build` after the commit.
3. **Tests**, no file changed: `pnpm test`, `pnpm lint`, `pnpm typecheck` (3),
   `pnpm test:e2e` (4) and bare `pytest` (6).

## Documentation Sync

4. `docs/changelogs/upcoming/<this item's folder>.md` [Any-Code-Change], under
   `## Internal`: the build and test tools change. No other entry fires: no
   command, key, guide, setup or skill changes, so there is no release note.

## Verification

- The QA plan on the ticket, in a real browser.
- Criterion 7 can only be checked after the push: GitHub's list of open alerts.
  Dependabot closes pull request 92 by itself once main has its version; the
  others stay open for the owner.
