---
verdict: accepted
judges: 1
---

# Review round 1 — Update the web app's development packages that have known vulnerabilities

**Who reviewed.** A separate read-only agent that did not make the change. It
read `13a140580` and recommended a rejection, because the changelog said that no
known vulnerability was left. It then read `ab9effee2`, where that is fixed, and
recommended accepting it once the two long suites had passed. The session that
made the change wrote this round and ran those suites. After `ab9effee2` come
three corrections to the spec's wording, which the reviewer asked for, and the
rounds.

## Acceptance criteria

1. Met: `pnpm audit` prints "No known vulnerabilities found", for the reviewer
   too.
2. Met: `pnpm install --frozen-lockfile` exits 0.
3. Met: `pnpm test` 373 passed, as on main; `pnpm lint`, `pnpm typecheck` and
   `pnpm check:build` exit 0.
4. Met: the end-to-end suite, 20 passed.
5. Met: 25 versions are new; the newest is `@babel/parser` 7.29.19, of
   2026-12-11.
6. Met: see below.
7. Not checkable before the push. All 9 open alerts are for version ranges that
   do not include the new versions, so they should close. It does not hold the
   verdict back: the result is checked after the push and written on the ticket.

## What else the reviewer checked

- With a search of its own, the advisories that each locked package's
  repository publishes. It found the six that the spec names, and no other.
- The lock file agrees with `package.json`, and all 386 integrity hashes are the
  npm registry's.
- No new version has an install script or an unexpected dependency, and npm's
  signatures of them are valid. It did not read every package's code.

## Records

`capabilities.yaml` declares nothing, which is right: no source file and no
built file changes.

## This repository's two rules

- **Bare `pytest`, as CI runs it**, on `ab9effee2`: `10053 passed, 199 skipped in 1315.44s (0:21:55)`.
- **`documentation-sync`**: the change fires one entry, the changelog, which is
  written. There is no release note, since nothing changes for a user, and no
  command, key, guide, setup or skill changes.

## Findings

None is open. TCW-251 holds the six advisories that are left.

## Autonomous decisions

- The reviewer's recommendation was followed both times. No second advisor was
  asked: the questions were of fact, and the registry and the advisories
  answered them.
