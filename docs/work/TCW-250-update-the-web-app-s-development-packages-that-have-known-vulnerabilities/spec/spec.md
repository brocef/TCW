# Spec — Update the web app's development packages that have known vulnerabilities

## Capability changes

None. No command, page or record behaves differently.

## Problem

On 2026-12-18 `pnpm audit` on main (`f32679899`) lists 12 problems: 2 critical,
4 high and 6 moderate. GitHub's Dependabot lists 9 alerts, for
`vite` (counted once for each of two files), `cross-spawn`, `minimatch` and
`@vitest/mocker`, and none for `ws` or `semver`.

| Package          | Locked now     | Problems                          | Fixed from    | Brought in by                             |
| ---------------- | -------------- | --------------------------------- | ------------- | ----------------------------------------- |
| `vite`           | 7.3.7          | 1 critical                        | 7.3.8         | `package.json`                            |
| `cross-spawn`    | 7.0.6          | 1 critical, 2 high (Windows only) | 7.1.1         | `eslint`                                  |
| `ws`             | 8.21.3         | 1 high                            | 8.23.0        | `jsdom`                                   |
| `minimatch`      | 11.0.4         | 1 high, 2 moderate                | 11.0.8        | `eslint`, through `pnpm.overrides`        |
| `@vitest/mocker` | 5.0.1          | 2 moderate                        | 5.0.3         | `vitest`                                  |
| `semver`         | 6.3.1 and 7.8.5 | 2 moderate                       | 6.3.2, 7.8.6  | `@babel/core`, `typescript-eslint`        |

The request names `vite`, `cross-spawn`, `minimatch`, `@vitest/mocker` and
`semver`. The one in `ws` was missed when it was written, and is covered here.

**The audit does not know everything.** It reads GitHub's public database, which
a project's own advisories reach late or never. On 2026-12-18 the advisories
that each locked package's own repository publishes were read too. They name
problems in five more packages, with a fix in the range already allowed:
`@babel/generator` 7.29.8, `brace-expansion` 5.0.12, `flatted` 3.4.4, `js-yaml`
4.3.2 and `set-cookie-parser` 2.7.2. They also ask for newer versions of `ws`
and `minimatch` than the table does.

**Who is affected.** Only people who work on TCW's web app. All but
`set-cookie-parser` are development packages. TCW uses `vite` to build
(`scripts/build_web.mjs`) and, through `vitest`, to test; no script here starts
its development server, which is what the critical alert is about.
`set-cookie-parser` comes with `react-router`, which the page uses, but it is
not in the built page. What TCW ships is that page, in `tcw/serve/dist`, served
by Python.

## Goals

1. `pnpm audit` reports no known vulnerability, and every other published
   security fix that the packages in use accept is taken, if it has been public
   for a week.
2. The web app is tested, built and served as before.
3. No version is taken that was published less than a week ago, so that a bad
   release has had time to be noticed.

## Non-goals

- New major versions, so also the two fixes that need a newer `jsdom`
  (Risks).
- Updates that fix no vulnerability: the rest of Dependabot's pull requests 90
  and 91.
- A check in CI that fails when a vulnerability is published. Dependabot
  already reports them.
- The Python side, which has one runtime dependency, `PyYAML`, and no alert.

## Design

1. `package.json`: `vite` 7.3.8; `vitest` 5.0.5, the newest fix release of the
   version in use; the `minimatch` override `^11.0.12`.
2. `pnpm-lock.yaml` alone: `cross-spawn` 7.1.2, `ws` 8.23.2, `semver` 6.3.2 and
   7.8.6, `brace-expansion` 5.0.13, `flatted` 3.6.1, `js-yaml` 4.3.3,
   `set-cookie-parser` 2.7.3, `@babel/generator` 7.29.19 and the `@babel`
   packages it needs. The packages that need these already accept them, so
   `package.json` gets no entry for them.
3. `@isaacs/nonrecursive-glob-match`, which `minimatch` needs, is locked at
   1.1.0, of 2026-11-05: every newer version is of 2026-12-17 or later.
4. The built page is rebuilt, and committed if it differs.

`pnpm install` keeps locked versions. `pnpm update`, or a change to what
`package.json` asks for, may move them to newer ones, published the same day
included. So does installing from another branch's lock file.

## Abstraction litmus test

No new operation, and none changed.

## Use cases

None: no Python code, command, record or served page changes, so the checklist's
questions (where TCW looks for things, whose things it touches, what it reads
across projects) have nothing to apply to. People who install TCW get no npm
package.

## Acceptance criteria

1. `pnpm audit` prints "No known vulnerabilities found".
2. `pnpm install --frozen-lockfile` succeeds.
3. `pnpm test`, `pnpm lint`, `pnpm typecheck` and `pnpm check:build` exit 0,
   with the same number of web tests as main, 373.
4. The end-to-end suite passes.
5. Every package version that `pnpm-lock.yaml` has and main's does not was
   published on or before 2026-12-11.
6. Bare `pytest` passes.
7. After the push, GitHub lists no open Dependabot alert for this repository.

## Risks

- Six advisories are left, for TCW-251. `ws` 8.23.2 has two high ones, fixed in
  8.23.4 of 2026-12-18; `minimatch` 11.0.12 and
  `@isaacs/nonrecursive-glob-match` 1.1.0 have a moderate one each, fixed on
  2026-12-17; `@asamuzakjp/css-color` 3.2.0 and `tldts` 6.1.86 have a moderate
  one each, fixed only in major versions that `jsdom` 26 does not accept. GitHub
  may open alerts for them later. They let hostile input slow, crash or exhaust
  a program, or concern rules for web domains; here these packages read only
  this repository's own files and tests.
- Two packages name no repository to check this way: `@radix-ui/colors` and
  `@radix-ui/react-icons`. `radix-ui/colors` and `radix-ui/icons`, which are
  probably theirs, publish no advisory.
- `cross-spawn` 7.1 changes how commands are quoted on Windows. Here only
  `eslint` uses it. The web tooling is not run on Windows by CI.
- `pnpm audit` knows only what has been published. A new problem may appear the
  day after.

## Notes

The versions were tried in a scratch copy on 2026-12-18: criteria 1 to 3 and 5
held.

The first version of this spec relied on `pnpm audit` alone. A reviewer found
the projects' own advisories before the first implement round was written, and
Problem, Goals 1 and 3, Design, criterion 5 and Risks were changed for it.
