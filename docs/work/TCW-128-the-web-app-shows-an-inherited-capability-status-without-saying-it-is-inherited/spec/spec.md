# Spec — The web app shows an inherited capability Status without saying it is inherited

## Capability changes

Changed: `tcw.capabilities/web`, which says what a capability's row and page show.

## Reproduction

Reproduced on 2026-12-18 on main (`dfff08322`). `core` has `shared/pay` with `Status: Supported`. Its child `app` has a `shared/pay` of its own that sets only `Gaps`. In `tcw serve` of `app`, the row and the page both show "Supported", and nothing says that `core` set it.

## Problem

A project's own capability that sets no Status takes it from the project it overrides. The row (`web/client/src/ui/shared-components.tsx`, line 462) and the page's badge (`web/client/src/ui/content-views.tsx`, line 314) print it as if the project had ruled on it itself.

The page cannot tell: the server does not say. The store does know. `Combined.declared_by` (`tcw/store/base.py`, line 435) names, for each field, the project whose declaration supplied it, and `_record` (`tcw/store/fs.py`, line 3226) drops it.

The command line tells the two apart only under `--scope down` and `all`, whose status lines add "(inherited)".

## Goals

- A capability whose Status comes from another project's declaration says so, with that project's name, in its row and on its page.

## Non-goals

- Other inherited fields, and a taxonomy entry's inherited fields.
- The command line's output, its `--json` included.
- The "Status by project" block and the counts under `down` and `all`, which already say it.

## Design

**D1.** `Capability` gains `status_from`: the ID of the project whose declaration sets the Status, or `None` when none does. Every store fills it when it combines the declarations.

**D2.** The server's records carry it as `statusFrom`, in lists and in details. The command line's records do not: its `--json` is a contract of its own, and nobody asked for it there.

**D3.** When `statusFrom` is another project than the one that owns the capability, the row shows "Supported (inherited)" and the page shows "inherited from `core`" beside the badge. The comparison is with the owner, not with the served project, so a parent's capability that itself inherits its status says so too. A row that shows counts by project is not changed.

## Abstraction litmus test

No new operation. A fact the model already computes is kept on the record. Taxonomy and capabilities are the repository's own files in both backends, and any store that combines declarations knows which one supplied a field.

## Use cases

- **UC-2, UC-3, UC-4:** a child that overrides part of a parent's capability is the setup that shows this. It now reads the status correctly.
- **UC-6** (the parent is missing): the entry is read from its own declaration alone, so there is no inherited status to mark.
- **UC-1:** nothing is inherited, so nothing changes.
- The checklist finds nothing else: nothing is located, written or fetched.

## Acceptance criteria

1. For `app` above, the row of `shared/pay` says "Supported (inherited)" and its page says "inherited from core".
2. After `app` sets its own Status, even to the same value, neither says so.
3. With three levels, where `core` sets the Status, `mid` overrides other fields and `app` overrides others again, `app`'s page names `core`.
4. A capability with no Status anywhere, and one read without its parent, say nothing about inheriting it.
5. `tcw capabilities show --json` and `list --json` print what they printed before.
6. Under `--scope down` and `all`, rows keep their counts and no "(inherited)" is added to them.

## Risks

- The server's answer gains a key. Its only reader is the page in the same package.
