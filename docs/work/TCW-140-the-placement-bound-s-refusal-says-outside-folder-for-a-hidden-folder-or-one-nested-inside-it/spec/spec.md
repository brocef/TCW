# Spec — Say why a manifest may not place a clone where it does

## Capability changes

None: no record describes these words.

## Problem

A manifest that is not the active project's own may place a clone only in a folder directly inside the one that holds its owner's repository. `_bound_problem` (`tcw/provision.py`) refuses everything else with one sentence, "places it at X, outside Y". That is untrue for five of the cases it covers: a hidden folder in Y, a folder deeper inside Y, an absolute path or one starting with `~` that leads to a folder in Y, a path through a folder that does not exist, and Y itself. `docs/guide/multi-repo.md` says that one word is used for all of them.

## Goals

- The refusal names the part of the rule the entry breaks, and gives the rule whole.

## Non-goals

- The rule itself, which does not change.
- The refusals beside it, for a home folder and for a repository git cannot read, which already say why.

## Design

One sentence, "places it at X<why>; a manifest that is not this project's own may place a clone only by a relative path, in a folder directly inside Y that is not hidden", where `<why>` is the first that holds of:

1. `, which is the folder holding its owner's repository`;
2. `, outside Y`;
3. `, inside Y but not directly`;
4. `, a hidden folder`;
5. `, by the path '<path>', which is not a relative one`;
6. `, by the path '<path>', which leads through a folder that is not there`.

Where the entry leads is worked out as today, links followed.

## Abstraction litmus test

No new operation, and none changes what it does.

## Use cases

- **UC-4 and UC-6:** a workspace's manifest that places a repository in the wrong folder; its owner learns what to change.
- **S-12 (Windows):** the words are chosen by comparing folders, as the check itself does, and not by text.
- Others: none. Only words change.

## Acceptance criteria

1. For an owner's repository in `repos/`, the entries `../../far/x`, `../x/base`, `vendor/base`, `../.base` and an absolute path to `repos/base` are each refused with the reason 2, 3, 3, 4 and 5 of the Design.
2. `../nowhere/../base`, with no `nowhere`, gives reason 6 (not on Windows, which shortens such a path first).
3. Nothing is cloned in any of them, and the exit code stays 1.
4. The guide's example shows the new words.

## Risks

- The text is long. It is one line for one entry, as before.
