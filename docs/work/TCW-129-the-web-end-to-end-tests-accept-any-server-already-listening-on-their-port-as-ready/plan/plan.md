# Plan — Let the end-to-end tests run only against the server they started

Implements `../spec/spec.md`. Worked in one branch with TCW-249, TCW-126 and TCW-127.

## Step 1 — The helper and its tests

`web/e2e/server.ts`, and `web/e2e/server.spec.ts` with one test for each case of criterion 3, using small Node programs in place of `tcw serve`.

## Step 2 — Its three users

`web/e2e/parity.spec.ts`, `web/e2e/jira.spec.ts`, `web/e2e/missing-parent.spec.ts`: start and stop the server with the helper, and drop the fixed ports.

## Step 3 — Prove it

Run the suite while another program answers on the three old ports, first with the old files, to see the wrong server accepted, then with the new ones. Run the suite twice at the same time.

## Documentation Sync

- `docs/changelogs/upcoming/`: one entry under Internal. No release note, and CONTRIBUTING.md names no port.

## Verification

The QA plan on the ticket.
