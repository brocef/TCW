# Spec — Keep the comments on a 3.x project's related projects

## Capability changes

None.

## Reproduction

A 3.x configuration with a comment on each `projects:` entry, and `# 3.0 inherits nothing between projects` directly above `projects:`. Run on 2026-12-19:

- Each comment on an entry is lost. The run names each: "a comment is dropped from tcw-config.yaml: # …".
- The comment above `projects:` stays where it was, and now stands above `taxonomy:`, where it is false and about something else. Nothing says so.

## Problem

`RemoveTop` (`tcw/store/config_edit.py`) takes the block with its comments, and leaves the lines above it. `SetTop` writes lists without comments.

## Goals

A comment stays with what it is about, and the person is told which to read again.

## Non-goals

- Judging whether a comment is still true. A program cannot.
- Comments in other blocks, which the run leaves in place.

## Design

1. A comment on an entry of `projects:`, on its lines or between it and the entry before it, is written above the item the entry becomes under `parents:` or `children:`. A comment indented deeper than the entry before it belongs to that entry, and so does one at the end of a relation's entries. A comment stays with the entry it stood beside where a project is named under two relations. Where `parents:` or `children:` is in the file already and does not change, nothing is written there, and the comments are dropped and named.
2. The comment lines directly above `projects:`, with no empty line between and not indented deeper, go with the block: above `parents:`, or `children:` without parents. Where neither is written, they are dropped and named. Where `projects:` is the first key of the file they stay, since they may be about the whole file.
3. A comment on or above a relation's name (`parent:`) has no line of its own afterwards. It is dropped and named, as today.
4. Each comment moved by 2 is named in the output, with the request to check that it still holds. One moved by 1 is not: it stays with its project.

5. A comment runs to the end of its line, with any `#` in it. Indented comments after the last entry go with the block, since they could otherwise become part of a text above it.

## Abstraction litmus test

No operation is added or changed. The migration is of a filesystem project's own files. The edits are private to the file editor.

## Use cases

- **UC-1 to UC-5, S-9:** any project with a `projects:` block, once, at its migration.
- **S-10:** comments are the person's own text in a file TCW writes.

## Acceptance criteria

1. A comment above an entry, at the end of its line, and inside its block: each stands above its project's item afterwards, in that order, and is not reported as dropped.
2. The comment above `projects:` stands above `parents:`, and the output asks to check it.
3. A comment on a relation's name is reported as dropped.
4. A comment separated from `projects:` by an empty line stays where it was.
5. A file without comments gives the same bytes as today.
6. The converted file still means exactly what was intended, which the editor verifies.

## Risks

- A comment above the first entry may be about the whole relation. It is kept there, which is closer than losing it.
