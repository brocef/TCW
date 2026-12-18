# Spec — Read the served project's own entry once on first load

## Capability changes

None. What the user sees does not change.

## Reproduction

Reproduced on 2026-12-18 on main (`dfff08322`), in Chromium driven by a script, against `tcw serve` on a file-based project `app` with one parent `core` beside it.

Open `/capabilities/own-cap` while the answer of `GET /api/work` takes 0.8 s longer than the two lists. `GET /api/capabilities/own-cap` is sent twice. The same happens for a taxonomy entry.

When the board answers before the lists, the entry is read once. That is why TCW-118's plan did not reproduce the report.

## Problem

The entry is read by an effect in `web/client/src/ui/app.tsx` that runs again when `listRead` changes (lines 809 and 848). `listRead` is the whole `data` object, which holds the board beside the two lists. So every answer of the board reads the entry again: the first one when it comes last, and later ones after a change of the stage or tag filter.

A failed read is tied to the same object (`against`, line 785), so an entry's error is also dropped and read again for a board answer.

## Goals

- A taxonomy entry or capability is read again when its lists were read again, and not when the board was.

## Non-goals

- The two requests a page makes for each list (the list shown, and what the forms suggest) stay; they answer different questions (TCW-113 plan choice 15).

## Design

**D1.** A number, `listsRead`, goes up each time `applyRecords` stores the answer of the two lists, whether or not one of them failed. The entry's effect depends on it in place of `data`, and a failed answer is tied to it.

A number is used rather than the list itself, because a list that could not be read again keeps its old array. After a save whose list read failed, the entry must still be read again, as it is today.

## Abstraction litmus test

No new operation, and no change to one. The change is in one browser component; no store or backend is involved.

## Use cases

- **All setups** that open a taxonomy entry or capability in the web app make one request fewer when the board is slow. That is most likely in **S-3** with Jira, where the board waits for Jira.
- The checklist finds nothing else: nothing is located, written or fetched from elsewhere.

## Acceptance criteria

1. With the board's answer held until after the lists', opening a capability's page sends one request for it. The same for a taxonomy entry.
2. A board read again later (a stage ticked) sends no request for an entry shown.
3. After a save of the entry, it is read again, also when the lists' read after the save fails.
4. An entry whose read failed keeps its error when the board answers, and sends no second request.
5. Every existing web test passes unchanged, or the round says why one had to change.

## Risks

- An entry that relied on the board's answer to be read again would now be stale. The only writers of an entry in the page are its own saves, and they read the lists again.
