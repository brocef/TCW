# Spec — Make tcw validate usable as a gate: suppressible references and graded exit codes

**Draft of 2026-12-18.** The choices under "Open choices" have not been put to the advisors yet.

## Capability changes

Changed: the capabilities that say what `tcw validate` reports and how it ends. One new: marking a link whose target is known to be missing. Their paths are settled with the open choices.

## Problem

Tried on 2026-12-18 with the code of `main` and the seventeen changes waiting beside it.

1. **A link that can never resolve fails every run.** In a term's description, `[gone](tcw://shop.taxonomy/never-was)` gives an error and exit code 1 (`_file_findings` in `tcw/validate.py`). Nothing can say that this is known. One such link from an imported history is enough to make the exit code useless, and a new dangling link goes unseen among the old ones.
2. **The exit code does not tell a dangling link from a broken record.** `_report` in `tcw/cli.py` gives 1 for any error.
3. **No finding says which check it is from.** A finding has a severity, a place and a message (`tcw/findings.py`). What was checked and passed, or was left out, is not said, apart from a note for some checks that were skipped.

Since the request was written, 4.0 has split what is wrong from what could not be checked here: a link into a project that is not on this machine is `unresolved` and does not fail the run. That settles a part of the reporter's trouble, and not the one above.

## Goals

- A person can mark one link as known to lead nowhere, and a run with no other problem passes.
- A mark that is no longer true is reported.
- A script can tell "only dangling links" from "something is broken".
- A run can say, for each check by name, whether it passed, failed or was skipped.

## Non-goals

- Checking `tcw://` addresses that are not links, as the request decided. A link with a title, `[x](tcw://… "title")`, is not checked today either (`_LINK_RE`). That is the same question.
- References in a record's fields, such as `parent` or `Subject`. One that names nothing makes the record wrong, and is mended in the record.
- The check of Jira's workflow, which is TCW-10.

## Design

1. **The mark** is a comment directly after the link: `[old ticket](tcw://shop.work/2019-01-01-x)<!-- tcw: known-missing -->`. It stands where the link stands, moves with the text, and is not shown to a reader. A link so marked whose target does not exist gives no finding. The closing lines on standard error say how many there are.
2. **A mark that is wrong** is a warning at the file: the target exists after all, or the comment follows no link.
3. **A mark does not hide** an address that is malformed, or one that is `unresolved`: neither is known to be missing.
4. **Every finding names its check.** `Finding` gets a field for it, filled where the finding is made. The names are a fixed list in one place.
5. **The report by check** is asked for with an option. The lines without it stay as they are, since scripts read them.
6. **The exit code** for a run whose only errors are dangling links: see the open choices.

### Open choices

- **A comment or a list in the configuration.** A list under a new key would be seen in one place. But a key TCW does not know is an error today, so each older TCW that reads the project would fail on it, and the list would not follow a link that is moved or removed. Leaning: the comment.
- **The exit code.** A code of its own, or an option that names the checks that may fail. The codes 0 to 7 have one meaning for every command (`docs/guide/cli.md`), and a script that tests for 1 today would miss a new one. An option keeps both. Leaning: the option, such as `--allow links`, which gives 0 when only that check fails and still prints its findings.
- **The report's form.** The request's sketch lists the checks with a mark each. Leaning: `--by-check`, one line per check with `pass`, `fail (<n>)` or `skip` and the findings below it, and no special characters.

## Abstraction litmus test

No new operation on a backend. A description is a file of the repository in both modes, and where a link leads is asked as today (`resolve_address`).

## Use cases

- **UC-1:** a project without a mark and without the options sees no difference.
- **UC-4, UC-6:** a link into a project that is not here stays `unresolved`, marked or not.
- **S-9:** an older TCW takes the comment for text and reports the link as today. No file format changes.
- The rest of the checklist is answered when the open choices are.

## Acceptance criteria

1. A marked link to nothing, and no other problem: exit code 0, no finding, and the count of known missing links on standard error.
2. A second link to nothing in the same file, not marked: an error, exit code 1.
3. A marked link whose target exists: a warning that names the file and the address.
4. A comment that follows no link: a warning that names the file.
5. A marked link with a malformed address: an error as today. One into a project that is not here: `unresolved` as today.
6. A mark inside code is text.
7. A rename of the target's owner rewrites a marked link like any other, and keeps the mark.
8. Without an option, what a run prints for a project with no mark is byte for byte what it is today.

Those for the exit code and the report by check follow the open choices.

## Risks

A mark can hide a link that should have been mended. It is written by hand, next to the link, and seen in a review.
