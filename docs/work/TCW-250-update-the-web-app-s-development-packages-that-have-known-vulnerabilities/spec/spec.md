# Spec — Update the web app's development packages that have known vulnerabilities

## Capability changes

None. No command, page or record behaves differently.

## Problem

On 2026-12-18 `pnpm audit` on main (`f32679899`) lists 12 problems: 2 critical,
4 high and 6 moderate. GitHub's Dependabot lists 9 alerts for the same
packages, counting `vite` once for each of two files.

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

**Who is affected.** Only people who work on TCW's web app. All of these are
development packages (`devDependencies` in `package.json`, or brought in by
one). TCW uses `vite` to build (`scripts/build_web.mjs`) and, through `vitest`,
to test; no script here starts its development server, which is what the
critical alert is about. What TCW ships is the built page in `tcw/serve/dist`,
served by Python.

## Goals

1. `pnpm audit` reports no known vulnerability.
2. The web app is tested, built and served as before.
3. No version is taken that was published only days ago, so that a bad release
   has had time to be noticed.

## Non-goals

- Updates that fix no vulnerability: the rest of Dependabot's pull requests 90
  and 91, and new major versions.
- A check in CI that fails when a vulnerability is published. Dependabot
  already reports them.
- The Python side, which has one runtime dependency, `PyYAML`, and no alert.

## Design

1. `package.json`: `vite` 7.3.8; `vitest` 5.0.5, the newest fix release of the
   version in use; the `minimatch` override `^11.0.10`. 11.0.8 fixes the listed
   problems but has a low one of its own.
2. `pnpm-lock.yaml`: `cross-spawn` 7.1.2, `ws` 8.23.1, `semver` 6.3.2 and
   7.8.6. The packages that need them already accept these versions, so
   `package.json` gets no entry for them.
3. `@isaacs/nonrecursive-glob-match`, which `minimatch` needs, is locked at
   1.1.0, of 2026-11-05. Five newer versions came out on 2026-12-17 and 18.
4. The built page is rebuilt, and committed if it differs.

The newest version this adds is `tinyexec` 1.5.1, of 2026-12-06, which `vitest`
brings.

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
   published on or before 2026-12-08.
6. Bare `pytest` passes.
7. After the push, GitHub lists no open Dependabot alert for this repository.

## Risks

- `cross-spawn` 7.1 changes how commands are quoted on Windows. Here only
  `eslint` uses it. The web tooling is not run on Windows by CI.
- `pnpm audit` knows only what has been published. A new problem may appear the
  day after.

## Notes

The versions were tried in a scratch copy on 2026-12-18: criteria 1 and 5 held.
