# Spec — The rename mention list matches ordinary words for a one-part name

## Capability changes

- **changed:** none declared. The records say that the places still naming an old identifier are listed, which stays true.

## Reproduction

On 2026-12-19, at commit 16651ae39, in a copy of `examples/unary/bookshelf`: `tcw taxonomy rename book volume` lists 53 lines as `names bookshelf.taxonomy/book, not rewritten`. None of them is a reference. All use the word "book" in a sentence, or as part of a name or title. In this repository, a rename of `project` would list 8,976 lines.

## Problem

`mentions` in `tcw/rewrite.py` looks for the full identifier and for the id-path as a whole sequence of parts. An id-path with several parts, such as `billing/invoices`, is not an ordinary word. One with a single part, such as `book`, mostly is. The list is meant for a person to act on, and a list of 53 wrong lines hides a right one. TCW-114 Design 6.4 asked for this match, so its rule changes here.

## Goals

1. A one-part id-path is listed only where it is written as a name.
2. Full identifiers and id-paths of several parts are listed as before.

## Non-goals

- Rewriting such places. What is rewritten does not change.
- Finding a one-part name that stands in a sentence without any mark. Nothing in the text tells it from the word.

## Design

A one-part id-path counts as written as a name in two places:

- **A code span that holds nothing else**, such as `` `book` ``. This is how documents name a term.
- **An argument of a command on the same kind of record**, in a code span or on a line that starts with the command, with or without `$ ` before it: `tcw taxonomy show book` for a term, `tcw capabilities …` for a capability, `tcw work …` for an item. `tcw project list` does not name a term `project`. The command may stand after another one, such as `printf … | tcw taxonomy add …`.
- **For a term, the value of a field in a `tcw capabilities` command**, such as `--field Subject=book,member`, since a capability names its terms there. (Added after the review.)

A field that holds id-paths needs no rule of its own. The rename rewrites those that are references, and reads a bare word in no other.

An item's folder starts with its date, so its one part is never an ordinary word. Items keep the plain match.

Counted over every term in the store, the lines listed fall from 134 to 0 in `bookshelf`.

## Abstraction litmus test

The operation is unchanged: after a rename, name the places that still use the old identifier. Which text counts is decided from a line alone, so any store that holds text can do it.

## Use cases

- **UC-1 to UC-4:** the same everywhere, since only this project's own text is read.

## Acceptance criteria

1. In a copy of `bookshelf`, `tcw taxonomy rename book volume` lists no line.
2. A line with `` `book` ``, with `` `tcw taxonomy show book` ``, or with `$ tcw taxonomy show book` is listed. A line with "a book", `name: Book`, `` `a book` ``, or `` `tcw project book` `` is not.
3. `bookshelf.taxonomy/book` is listed wherever it stands, and `loan/due-date` as before.
4. A renamed work item is listed as before.

## Risks

- A one-part name in a plain sentence, meant as a reference, is no longer listed. Today it is one line among many that are not.
