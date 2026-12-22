# Spec — Say why the user-wide file takes no tcw-version line

## Capability changes

Changed: `tcw.capabilities/cli/override-the-team-configuration-for-myself`, which does not say it.

## Problem

`~/.config/tcw/config.yaml`, the **user-wide file**, applies to every project a person works in. With `tcw-version: 4.4.2` in it, every command run in a project stops with exit code 1:

`…/tcw/config.yaml: tcw-version: a shared key; a personal file cannot set it`

Checked on 2026-12-22 on main (`338fc8a7e`). The message comes from `_allowed` (`tcw/config.py`, near line 675), which gives it for any key only the team may set. It is wrong here: `tcw-version` says which format a file follows, and is not a setting anyone shares. TCW asks for this very line in a project's personal file, so writing it here is an easy mistake, and the message does not say how to undo it.

## Goals

- The message says why this file takes no such line, and what to do.

## Non-goals

- Accepting the line. See the design.
- Any other key.

## Design

**D1. The line is still refused.** Every TCW on the machine reads the one file, and TCW 3.x refuses the line (`v3.0.2`, `tcw/config.py:369`). If 4.x accepted it, a person who uses both would write a file that stops 3.x. A version that is accepted and ignored would also claim something nobody checks.

**D2. The message** becomes `<file>: tcw-version: the user-wide file takes no version, since every TCW on this machine reads it; remove this line`. The exit code stays 1.

The words are for that file alone. The same check serves `.tcw/tcw-config.local.yaml` and the override variables, whose messages do not change.

**D3.** `tcw project config --origin` lists the values of personal files that were not used, with a reason. For this line the reason says the same, not "shared key".

## Abstraction litmus test

No new operation. The user-wide file is read by the configuration code, whichever backend keeps the work.

## Use cases

- **S-5** (personal configuration): the case itself.
- **S-9** (an old and a new TCW on one machine): the reason for D1.

The checklist: one file's message changes. Nothing is written and nothing is read across projects.

## Acceptance criteria

1. With the line in the user-wide file, `tcw work list` and `tcw validate` exit 1 with D2's message, and "a shared key" is not in the output.
2. Another key that only the team may set, such as `work.path`, still gets today's message there.
3. `.tcw/tcw-config.local.yaml` with a `tcw-version` line works as today.

## Risks

- A script that looks for the old message text. None is known, and messages are not promised.
