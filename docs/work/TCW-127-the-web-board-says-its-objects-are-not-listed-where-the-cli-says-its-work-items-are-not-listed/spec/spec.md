# Spec — Say what an unavailable project leaves out in the CLI's words

## Capability changes

None. `tcw.capabilities/web` says that such a project is named with its reason, and does not give the words.

## Reproduction

Reproduced on 2026-12-18 on main (`dfff08322`), in Chromium driven by a script, against `tcw serve` on a file-based project `app` with one parent `core` beside it.

In the code: `leftOut` in `web/client/src/ui/app.tsx` (line 743) gives "its objects are not listed" on every page. `tcw work list --scope down` gives "its work items are not listed".

## Problem

For a project that cannot be read, the web app and the command line describe the same gap in different words. The command line has one phrase for each kind of list (`LEFT_OUT` in `tcw/tree_scope.py`, line 396, and `tcw/work/cli.py`, line 335). TCW-113's spec gives the same words.

## Goals

- The notice above a list uses the command line's words for that list.

## Non-goals

- The notice for a project read only to count children and blocks is not changed.

## Design

**D1.** `leftOut` gives, by page: "its work items are not listed", "its taxonomy entries are not listed", "its capabilities are not listed".

The ticket names the board alone. The other two pages have the same words from the same line and the same counterpart in the command line, so all three are changed.

## Abstraction litmus test

No new operation, and no change to one. The change is in three sentences of one browser component; no store or backend is involved.

## Use cases

- **UC-6** (a related project that is not on this machine) is the setup that shows this notice. Its requirements do not give the words.
- The checklist finds nothing else.

## Acceptance criteria

1. Under a scope that covers an unavailable project, the Work page says "so its work items are not listed", the Taxonomy page "so its taxonomy entries are not listed", and the Capabilities page "so its capabilities are not listed".
2. "its objects are not listed" is on none of them, and nowhere in `web/client/src`, `docs/guide` or the built page.
3. The notice about children and blocks is as before.

## Risks

- None known. Nothing reads this text.
