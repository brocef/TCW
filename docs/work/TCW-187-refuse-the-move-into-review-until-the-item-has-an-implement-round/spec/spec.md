# Spec — Refuse the move into review until the item has an implement round

## Capability changes

None: this is this repository's own configuration, not something TCW does for its users.

## Problem

`.tcw/tcw-config.yaml` binds `.tcw/hooks/require_artifact.py` as a check before `plan` and `implement`, and none before `review`. An item can reach review with no round that says what was done, as TCW-185 did. The script reads one document, the file `tcw work path <item> <stage>` prints. For `implement` that command prints the folder of the rounds, which the script cannot read.

## Goals

- The move into `review` is refused while the item has no implement round, or while the newest one is blank.

## Non-goals

- A check in TCW itself, for every project. The stages after `implement` can be switched off and projects write rounds in their own way, so that is a decision about the product. This one can be taken back by deleting a line, and shows whether the check is worth having.
- Whether the newest round is newer than the last review. `tcw work advance` to `completed` already compares them.
- What a round says.

## Design

When the path that `tcw work path` prints is a folder, the script looks in it for files named `round-<number>.md`, and reads the one with the highest number as it reads a document: missing or blank refuses. The rounds are files of the repository for every backend, so reading them is allowed. `implement` is a stage every project has, so the case of a disabled stage does not arise. The check is bound under `review`, `pre`.

## Abstraction litmus test

No operation changes. The script asks TCW where the rounds are, and composes no path in the store.

## Use cases

- None: a check of this repository alone.

## Acceptance criteria

1. An item with no implement round is refused the move into review, with a message that says what is missing; its stage does not change.
2. The same when the newest round is blank, though an older one is not.
3. With a round written, the move goes through. Round 10 is newer than round 9.
4. The moves into `plan` and `implement` behave as before.
5. `.tcw/tcw-config.yaml` binds the check, and a test fails if it does not.

## Risks

A move by hand in Jira runs no check, as for the others.
