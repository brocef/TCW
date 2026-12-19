# Spec — Correct documentation that assumes date-named item folders and leaves Pi out

## Capability changes

None.

## Problem

Two sentences are no longer true. `skills/documentation-sync/references/release-notes-and-changelogs.md:31` says that folder names start with a date; in Jira mode they start with the ticket's key. `docs/guide/configuration.md:563` says the commit-hook example works the same under Claude Code and Codex, and leaves out Pi. Both were still there on 2026-12-18. A search of the guides, skills and agent guides found no third place.

## Goals

- Both sentences say what is true in both modes and for all three harnesses.

## Non-goals

- Any change of what a command does.

## Design

The first says what a name starts with in each mode, and that a ticket's key says nothing about when. The second names Pi.

## Abstraction litmus test

No operation: documentation only.

## Use cases

None changes. Only what a document says does.

## Acceptance criteria

1. The reference says what a folder name starts with where work is in files, and where it is in Jira.
2. The guide names Claude Code, Codex and Pi.

## Risks

None known.
