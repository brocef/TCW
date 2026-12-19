# Spec — Keep a hand-quoted "tcw-version" key as written when a state file is edited

## Capability changes

None.

## Reproduction

On 2026-12-18, with the code of `main`. The first line of a term's `tcw-taxonomy.yaml` is written by hand as `"tcw-version": 4.0.0  # by hand`. `tcw taxonomy set desk --label a=b` writes the file with `tcw-version:` and the running version, unquoted, and the comment is gone.

## Problem

An edit of a state file keeps its `tcw-version` line exactly as written (`fields_text`, `tcw/object_folders.py:757`). The line is found with a pattern that knows the key only without quotes (`_VERSION_LINE`, `tcw/object_folders.py:624`). A quoted key is the same key in YAML, and the file is read without a complaint.

The request asks to decide whether an edit should keep the key as written. The code decided that for every other spelling of the line, so this is a spelling it misses and no new decision.

## Goals

- A `tcw-version` line with the key in single or double quotes is kept as it is.

## Non-goals

- Other spellings YAML allows: a key with `?`, a mapping in braces, or a value on the next line. Nobody writes them by hand, and the file stays right.
- When the version in a file changes. It does not change in an edit, as today.

## Design

`_VERSION_LINE` takes an optional quote, single or double, and the same one after the key. Everything that asks for the line uses this one pattern: the state files of terms and capabilities, front matter, and `tcw-work-item.yaml`. A line is kept only when it gives a version by itself. One whose value is on the next line, or one of a JSON file, with its comma, is replaced by this TCW's version line, as before this change for a quoted key: kept alone, it would leave a file that cannot be read.

## Abstraction litmus test

No new operation. How a file's line is written is the filesystem's own matter.

## Use cases

None in particular: a file edited by hand can be in any of them.

## Acceptance criteria

1. The reproduction: the line is byte for byte what it was, and the label is added.
2. The same with single quotes, in a front-matter record, and in a work item's state file.
3. A line with two different quotes, or one only, is not taken for the version line.
4. A file with the key unquoted is written as today.
5. The value on the next line, with the key quoted or not, and a JSON file with its keys at the start of the line: the file can be read after an edit.

## Risks

None known.
