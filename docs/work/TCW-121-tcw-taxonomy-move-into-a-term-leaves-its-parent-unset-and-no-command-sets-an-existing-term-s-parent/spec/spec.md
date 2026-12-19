# Spec — Set the parent of an existing term with a command

## Capability changes

New: `taxonomy/change-a-terms-parent`. Changed: `taxonomy/rename-or-move-a-term`, which says how to set the parent after a move.

## Problem

`tcw taxonomy set` takes labels only (`_set`, `tcw/taxonomy/cli.py`). A term that exists gets a parent, another one or none only by a hand edit of its state file. `tcw taxonomy move --into <term>` moves the folder and then warns that the parent is not set, and the only way to set it is that edit. `tcw capabilities set --parent` has done this for capabilities since 4.0.

## Goals

- `tcw taxonomy set <term> --parent <term>` sets a term's parent, and `--parent ''` clears it, as for capabilities.
- The warning after a move names the command.

## Non-goals

- `move --into` setting the parent. The place of a folder never declares a parent; `parent` does, for all three kinds of object. A move that changed it would be the one exception, and would also set a parent nobody asked for.
- Moving the folder when the parent changes.
- Dropping one entry of a Feature's `vocabulary`.

## Design

`set` takes `--parent`, alone or with `--label`, and needs one of them. The parent is any term TCW can find, as `add --parent` finds it, one of another project included, and is written as its full identifier. The store refuses the term itself and a loop, as the capabilities store does; that check moves to what both tree stores share. At an inherited term it writes this project's override. As `capabilities set` does, it warns when the folder sits in that of another term.

The warning for a folder and a parent that differ ends, for a term or a capability, with the command: "set it with tcw taxonomy set <path> --parent <folder's term>, or move the folder". `tcw work` keeps its words.

## Abstraction litmus test

Setting a term's parent is a change to one field, which any store can make. It belongs to the taxonomy store's interface, beside `set_labels`.

## Use cases

- **UC-1 to UC-4:** a term of the project itself, and a parent in another project.
- **S-2 (harnesses):** a command is the same in each.

## Acceptance criteria

1. `set refund --parent invoice` writes `parent:` with the full identifier, prints nothing, and names the file it wrote.
2. `--parent ''` clears it. For an override it removes the inherited parent.
3. A parent in another project is written, and the folder stays where it is.
4. The term itself as its parent, or a loop: exit 2, nothing written.
5. A parent that does not exist: the error of `add --parent`.
6. `--parent` with `--label` writes both at once. Neither: exit 2.
7. After `move --into <term>` the warning names a command that, run as printed, ends the warning.
8. The same under `record-layout: front-matter`.

## Risks

The warning's words are in tests and perhaps in guides; the implementation searches for them.
