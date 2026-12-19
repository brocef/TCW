# Spec — The migration guide's install step should say to check which tcw runs when two installs exist

## Capability changes

None.

## Problem

Step 4 of "Before you start" in `docs/upgrading/migration-guide-3.X-to-4.0.0.md` says to run `pipx upgrade tcw-cli` and that `tcw --version` then prints 4.0.0. With a second install earlier on `PATH`, the 3.x command keeps running, and the guide does not say what to do.

## Goals

- Someone with two installs finds out from the guide, and can mend it.

## Non-goals

- Any change of what a command does.

## Design

The step says what it means when a 3.x version is still printed, how to list every install, and the two ways out. It also says "or a later version", since 4.0.0 is no longer the newest. The README is left alone: it describes a first install, and `skills/setup/references/install.md` has the full procedure for a `tcw` that is already there.

## Abstraction litmus test

No operation: documentation only.

## Use cases

None changes. Only what a document says does.

## Acceptance criteria

1. The step gives the command that lists every `tcw`, on macOS and Linux and on Windows.
2. It says how to remove the old one, or to put pipx's first.

## Risks

None known.
