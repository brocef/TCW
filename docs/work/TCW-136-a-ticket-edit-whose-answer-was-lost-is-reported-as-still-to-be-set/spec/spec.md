# Spec — Say that a ticket edit whose answer was lost may have been made

## Capability changes

None: the record of moving an item does not quote these words.

## Reproduction

On 2026-12-18, with the code of `main`.

Read from the code, and pinned by a test: in `test_ac12_failed_edits_are_finished_by_running_again` (`tests/work/jira/test_jira_move.py`) Jira answers an edit with 500, and the message says "still to be set" for that ticket.

## Problem

`_set_items` (`tcw/work/jira/backend.py`) names the ticket at which it stopped, and all after it, as still to be set. When the edit was sent and its answer was lost, Jira may have made it. A person who then looks at the ticket finds the value set, against what TCW said.

## Goals

- The message tells the ticket whose edit is in doubt apart from those not tried.

## Non-goals

- Reading the ticket again to find out. Jira was just out of reach, and running the command again settles it.
- The report of `tcw migrate`, which has words of its own.

## Design

An edit that stops with `Unreachable` marks its ticket as in doubt. The message says "may or may not have been set: <key>", then "still to be set: <keys>" for those after it, if any. The closing advice to run the command again stays. An edit Jira refuses was not made, and a ticket that could not be read was never edited: both stay "still to be set".

## Abstraction litmus test

No new operation: the text of an error.

## Use cases

- **UC-5 and S-3 (Jira), S-8 (partial failure):** a connection lost during a rename.

## Acceptance criteria

1. An edit answered with 500, or whose connection drops: that ticket is named as one that may or may not have been set, and not as still to be set.
2. Those after it are still to be set. With none after it, those words are absent.
3. An edit Jira refuses (400): the message is today's.
4. The ticket cannot be read before its edit: the message is today's.
5. Running the command again finishes the move, as today.

## Risks

Only words change.
