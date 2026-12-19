# Implement round 1 — Migrate reads a migrated project's manifests where TCW 4 would skip them

## What was done

On the branch `fix/manifests`.

- `tcw migrate` reads the two manifests of a related project that is already migrated by TCW 4's own function, `manifest_entries`: neither when one has a problem, and no personal one with `TCW_NO_PERSONAL_CONFIG`.
- Where TCW 4 would fail the lookup, the run stops with B5 and names the file.

## Test result

The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6.

## What the plan or the spec got wrong

- The spec gave a manifest with a problem no say in whether the active project needs an entry of its own. A related project that names no other has no lookup that stops the run, so a needed entry was left out. Such a manifest now counts as one that decides otherwise, and the entry is written.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- A run now stops at a damaged manifest of a related project in some cases where it went through before and the result was right, such as a child with another parent. The message is true, and the file has to be mended anyway.
- Where the question is only whether the active project needs its own entry, the entry is written and the run goes on: that entry is read first, so it is right whatever the mended file says.
