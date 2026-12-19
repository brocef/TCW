# Spec — Make the documentation layout checks catch the cases they currently miss

## Capability changes

None. Only tests change.

## Problem

Three checks of this repository's own documents are looser than they read. Item 3 of the request was done by TCW-201.

1. `map_patterns` (`tests/test_documentation_layout.py`) stops at the first line after the table's start that does not begin with `|`. A row after a blank line, or an indented one, is ignored and not reported.
2. `test_the_sentence_table_names_every_bound_file` (`tests/test_repo_lifecycle.py`) compares the table with the files the configuration binds. Removing a binding and its sentence together passes.
3. `MOVED` leaves out two old prefixes, `docs/guide/examples/` and `docs/migration-guide-`.

## Goals

1. A row of the folder map is read or reported, wherever it stands under its heading.
2. A binding cannot be removed without a test failing.
3. A live file that names one of the two prefixes is reported.

## Non-goals

- The three limits that TCW-201's review noted in the comment on this item: a fence of four backticks, headings with inline HTML, and prose that starts with `|`. None occurs, and each fails loudly.

## Design

1. `map_patterns` takes the first line under the heading that starts with `|` and every line after it up to the next empty one, as Markdown does, so a row need not start with `|`. A row after that, up to the next heading, raises `MapError` with the row.
2. A test names the bound files and where each is bound as a fixed list, and compares it with the configuration.
3. `MOVED` gains both prefixes. Where a live file names one on purpose, it goes in `NAMES_A_MOVED_PATH` with its reason.
4. The padding of the two tables needs nothing: Prettier has formatted both since, and changes neither.

## Abstraction litmus test

No operation is added or changed.

## Use cases

None: these are tests of this repository's own files.

## Acceptance criteria

1. A map whose last row follows a blank line raises `MapError` naming the row; so does one whose indented row stands apart. An indented row within the table is read.
2. With one binding removed from the configuration, and its sentence from the table, a test fails and names the file.
3. A line naming `docs/guide/examples/x` or `docs/migration-guide-2.8` is found.
4. The repository passes all of them.
