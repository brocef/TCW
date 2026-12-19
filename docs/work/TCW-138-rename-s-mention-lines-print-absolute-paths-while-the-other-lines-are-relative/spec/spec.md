# Spec — Print the lines that name an old identifier with paths as the rest of a rename spells them

## Capability changes

None: no record describes these words.

## Problem

`mentions` (`tcw/rewrite.py:553`) writes each line with `path_text(file)`, which is the absolute path. Every other line of a rename or move uses `shown` (`tcw/output.py:34`), which gives a path relative to the current folder when the file is inside it: `rewrote …`, `moved …`, `removed the empty folder …` (`tcw/move.py:425`, `:446`).

## Goals

- One spelling of a path in the output of one command.

## Non-goals

- Which lines count as a mention. TCW-137 is about that.

## Design

`mentions` spells the file with `shown`. Outside the current folder, as with `tcw -C`, the path stays absolute, as in the other lines.

**The sweep.** `path_text` is used for errors and warnings all over TCW, on purpose, since those are read away from the command. `mentions` is the only progress line of `tcw/move.py` and `tcw/rewrite.py` that used it.

## Abstraction litmus test

No new operation, and none changes what it does.

## Use cases

- **UC-1, UC-3:** a command run in the project's folder prints shorter lines. In a monorepo, a work store outside the current folder still gives absolute paths.
- Others: none. Only words change.

## Acceptance criteria

1. `tcw taxonomy rename`, `tcw capabilities rename` and `tcw work rename`, run in the project's folder, print `docs/…/<file>:<line>: names <old>, not rewritten`.
2. Run from a folder that does not hold the file, the path is absolute.
3. `--json` output does not change.

## Risks

- A script that reads these lines from standard error sees other paths. They are not part of the `--json` output.
