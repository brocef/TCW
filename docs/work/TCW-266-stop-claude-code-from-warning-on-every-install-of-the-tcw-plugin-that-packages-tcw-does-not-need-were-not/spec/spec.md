# Spec — No warning about packages TCW does not need

## Capability changes

None. Installing the plugin works as before, without a message that was wrong.

## Problem

`package.json:31` lists six packages under `dependencies`. They are what the web app is built from, and a release carries it built (`tcw/serve`, checked by `pnpm check:build`). Claude Code reads `dependencies` as packages the plugin needs to run. It cannot install them from a pnpm lockfile, and says after every install that "parts of it may not work".

## Goals

- Installing TCW in Claude Code shows no such message.

## Non-goals

- New versions of any package. TCW-251 and two open pull requests have those.

## Design

1. The six entries move from `dependencies` to `devDependencies` in `package.json`, at the same versions, and `pnpm-lock.yaml` with them.
2. Pi installs a git package's Node.js packages with `--omit=dev` (`dist/core/package-manager.js` of `@earendil-works/pi-coding-agent`). It then downloads none for TCW. The README's paragraph that says it does is corrected.
3. A test holds that `package.json` lists no `dependencies`.

## Abstraction litmus test

No new operation: only the list of packages changes.

## Use cases

- S-2 (which harness): Claude Code shows no message, Pi downloads less, and Codex reads neither list.
- The checklist's other questions do not apply: no project, store, backend or file format is touched.

## Acceptance criteria

1. `package.json` has no `dependencies`, and the six packages are in `devDependencies` at the versions they had.
2. `pnpm-lock.yaml` differs only in which list names the six: no resolved version changes.
3. After a clean `pnpm install --frozen-lockfile`, `check:build`, `prettify:check`, `lint` and `test` pass, and the built web app is unchanged.
4. Installing TCW from a git marketplace into a separate Claude Code configuration folder prints no message about packages, and it does before the change.

### Coverage

| #   | Design 1 | Design 2 | Design 3 |
| --- | -------- | -------- | -------- |
| 1   | `test_no_package_is_needed_to_run_tcw` | n/a: the README | the same test |
| 2   | by comparing the files | n/a: the README | n/a: another file |
| 3   | CI's `web-build`, and by hand | n/a: the README | n/a: another file |
| 4   | by hand | n/a: another harness | n/a: another file |

## Risks

- Someone who installs without development packages can no longer build the web app. No script or workflow here does so.
