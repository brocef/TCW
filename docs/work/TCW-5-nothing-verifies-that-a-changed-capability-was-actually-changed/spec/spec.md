# Spec — Nothing verifies that a changed: capability was actually changed

## Capability changes

- **Changed:** `tcw.capabilities/work/advance-a-work-item`, which describes the checks of a move; `tcw.capabilities/work/declare-capability-changes-in-a-child-projects-ledger`, which describes them for another project's ledger; and `tcw.capabilities/cli/validate-a-project`, which reports a damaged starts file.

## Problem

An item's `capabilities.yaml` lists the records it changes. When the item leaves implementation, the records gate (`_capability_problem` in `tcw/work/gates.py`) refuses a `new:` entry that is absent or still Missing, and a `removed:` one that is still there. Of a `changed:` entry it asks only that the record exists. An item can declare five changed records, edit none and pass, and the ledger goes on describing the old behavior as current. Of the 45 items of this repository that declare a `changed:` entry, two have one that no commit naming the item touched.

## Goals

- The gate refuses a `changed:` entry whose record is the same as when the implementation started.

## Non-goals

- Whether the text is right, or was touched and put back: the check compares content.
- Entries whose start is not known: added during the work, or in an item that was moved by hand.
- Refusing an item that has no `capabilities.yaml` at all (the second part of the request). The texts of the spec, plan and implement stages now each tell the agent to write that file, and review checks it, which is the answer the request itself calls possibly "the honest fix". A refusal would stop projects that keep no ledger, and items whose spec stage was skipped.
- A move made by hand, such as dragging a ticket in Jira: no gate of TCW runs on one.

## Design

**D1. What is recorded, and when.** The first forward move into the implementation stage records the revision of each record then listed under `changed:`, on both axes. It is recorded once. A later move there records nothing, whether review sent the item back or it came from an earlier stage again: by then a record may already have been edited, and a start taken from the edited text would make the gate refuse an item that did its work. So nothing is recorded when the file exists, when the item has an implementation round, or when the move goes backward. For the same reason the file is written even when it has nothing to record, as long as the item has a `capabilities.yaml`: it then says that the start has passed, also for an item that goes back to plan with no round written. An item that moves back to the implementation stage or before it without a starts file and without a round, because it had no declaration when it started or was already at implement when TCW was upgraded, gets an empty one at that move, for the same reason, and so does one that is discarded at that stage or after it, since it may be taken up again; so does one forced into the implementation stage from no stage at all. `--dry-run` records nothing.

**D2. Where.** In a file of its own in the item's folder, `capabilities-start.yaml`, which only TCW writes: `{schema: 1, revisions: {<full identifier>: <revision>}}`. Not in `capabilities.yaml`, which people edit and the web app rewrites whole. It is written before the stage's `post` hooks, so a hook that commits the folder takes it along.

**D3. The revision is of the owner's own declaration**: its fields, its description and its attachments, without what it inherits. Otherwise a parent's edit would count as this item's change. It is made from what they say, not from the files' text, since TCW rewrites that itself: the `tcw-version` line, the spacing, the record layout.

**D4. The refusal** names the entry and both ways out: change the record, or take the entry out of `capabilities.yaml` when it was listed by mistake. It says that this checkout was read, since the records may have been changed in another one. `--force` overrides it as it does any gate, and still names what was not compared.

**D5. What could not be compared** because its start is not known passes, and the move says so in one line that names the entries: no start recorded, or an owner that was not on this machine at the start. A record that was renamed has a new identifier and so no start: a rename is itself a change. The rename commands therefore leave the starts file alone, and do not list it among the files that still name the old identifier. A record that has a start and can no longer be read is refused: it is not known to have changed. At the start such a record is left out, and whatever else goes wrong while the starts are recorded is reported and stops nothing, since the item has moved by then.

## Abstraction litmus test

The store answers one question: a token for the record's own content, which changes when the content does. A tracker has one, such as a version number or an update time. No git history is read.

## Use cases

- **UC-4, UC-6:** an entry owned by a project that is not here cannot be compared, and is named as such.
- **S-3:** both backends keep the item's folder, so both work alike.
- **S-4, S-7:** the file is committed with the folder, so another checkout compares with the same start. Someone else's edit of the same record in the meantime counts as a change.
- **S-9:** an item already at implement when TCW is upgraded has no recorded start, and passes with the line.

## Acceptance criteria

1. An item that declares a changed capability and leaves it as it was is refused past implementation, with exit 3, naming the entry and both ways out. After an edit of its description, or of a field, it passes.
2. The same for a taxonomy entry.
3. An edit of the parent's record alone does not satisfy an entry that names this project's override.
4. An item sent back by review and moved to implement again keeps its first start, and an entry that was added and edited before that is not refused.
5. An entry added during the work, and an item with no recorded start, pass with one line that names what was not compared.
6. `--dry-run` writes nothing, and says whether the gate would pass.
7. `tcw validate` accepts the new file and reports one that is malformed, once, in both backends and without `--remote`, and the gate refuses on one.
8. An item with no `capabilities.yaml` gets no file when its implementation starts. An item is not refused for a change it declares later, also after it went back to an earlier stage, whether it had an empty declaration at the start, none, or was begun before starts were recorded.
9. Renaming a record does not list starts files as mentions.

## Risks

- An item that declares a change it does not make is now refused where it passed. That is the point, and the message says what to do.
- A record edited before the item moves into implement looks unchanged. The guide says to use `--force` with a reason there. TCW cannot tell this case from a forgotten change. The same goes for an epic whose part changed the record first, and for an item with no recorded start that was taken back by hand.
