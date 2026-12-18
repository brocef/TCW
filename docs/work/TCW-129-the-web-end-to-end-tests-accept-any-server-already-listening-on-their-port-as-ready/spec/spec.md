# Spec — Let the end-to-end tests run only against the server they started

## Capability changes

None. Test tooling only.

## Reproduction

Reproduced on 2026-12-18 on main (`dfff08322`), in Chromium driven by a script, against `tcw serve` on a file-based project `app` with one parent `core` beside it.

In the code: each of the three files in `web/e2e` starts a server on a fixed port (8891, 8892, 8895), then asks that port for an answer until one comes (`parity.spec.ts` line 66, `jira.spec.ts` line 61, `missing-parent.spec.ts` line 51). Any program that answers there is taken as ready.

## Problem

When a server is left over from an earlier run, or another program uses the port, the tests run against it. The server under test refuses to start on a port in use, but only after the first answer has been accepted, so the run goes on against the wrong one.

## Goals

- A test run cannot use a server that it did not start.
- Two runs at the same time on one computer do not disturb each other.

## Non-goals

- `pnpm test:e2e` stays out of CI, as today.

## Design

**D1.** The server is started with `--port 0`, which lets the operating system pick a free port. `tcw serve` prints its address alone on standard output once it listens (`tcw/serve/server.py`, line 479), and so does the Jira launcher, which calls the same function. The tests take the address from the output of the process they started.

This replaces the check the ticket suggests (a value the test sets and asks for). Nothing is asked of a port that may be another program's, and a port in use cannot happen.

**D2.** One helper, `web/e2e/server.ts`, starts a server and stops it, for all three files. It fails with the server's own error text when the server ends before it prints its address, and after a time limit when it prints none.

## Abstraction litmus test

No new operation, and no change to one. The change is in test files; no store or backend is involved.

## Use cases

- **S-4** (several copies of a checkout on one machine) gains: runs in two worktrees no longer share ports.
- **S-12** (operating system): nothing in the helper is particular to one.
- No product setup is affected.

## Acceptance criteria

1. With another program answering 200 on ports 8891, 8892 and 8895, the whole end-to-end suite passes.
2. No file in `web/e2e` names a port.
3. The helper's own tests show that it fails with the error text of a server that ends first, fails in the time limit for one that prints no address, and ends the process it started in both cases.
4. Two runs of the suite at the same time both pass.

## Risks

- A screenshot that contained the address would change with the port. None does: the suite passes with a different port on each run.
