# Spec — Make tcw validate usable as a gate: suppressible references and graded exit codes

## Capability changes

- Changed: `cli/validate-a-project` (the option, and the closing lines for each check).
- New: `cli/mark-a-link-as-known-to-be-missing`.

## Problem

Tried on 2026-12-18 with the code of `main` and the changes waiting beside it.

1. **A link that can never resolve fails every run.** In a term's description, `[gone](tcw://shop.taxonomy/never-was)` gives an error and exit code 1 (`_file_findings` in `tcw/validate.py`). Nothing can say that this is known. The reporter has 17 such links, in history imported from another tracker, and a new dangling link goes unseen among them.
2. **The exit code does not tell a dangling link from a broken record.** `_report` in `tcw/cli.py` gives 1 for any error.
3. **A run does not say which checks it made.** Several checks return no findings when they did not run: after a problem in the project graph, or in two stores that overlap, the run ends; a YAML problem skips the taxonomy and capability checks; a configuration problem skips the work checks. Only some of these are said.

Since the request was written, 4.0 has split what is wrong from what could not be checked here: a link into a project that is not on this machine is `unresolved` and does not fail the run. That does not settle the three points above.

## Goals

- A person can mark one link as known to lead nowhere, and a run with no other problem passes.
- A mark that is no longer true is reported.
- The exit code can tell "only dangling links" from "something is broken".
- Every run says of each check, by name, whether it passed, failed or was skipped, and why it was skipped.

## Non-goals

- Checking `tcw://` addresses that are not links, as the request decided. A link with a title, `[x](tcw://… "title")`, is a link and is not checked either (`_LINK_RE`). That is a fault of its own, and needs an item of its own.
- References in a record's fields, such as `parent` or `Subject`. One that names nothing makes the record wrong, and is mended in the record.
- The check of Jira's workflow, which is TCW-10. It adds its line to the report.
- JSON output.

## Design

### 1. The mark

`[old ticket](tcw://shop.work/2019-01-01-x)<!-- tcw: known-missing -->`

1. The comment follows the link's closing parenthesis, with spaces or tabs between them at most. It marks that one link. Upper and lower case count, and the spaces inside the comment do not.
2. A marked link whose target does not exist gives no finding. "Does not exist" is the lookup's outcome `MISSING` (`tcw/locate.py`): the project is known, its store was read, and the object is not in it.
3. Any other outcome is reported as without the mark: a malformed or 3.x address, a project that nobody declares, a store that could not be read, and a project that is not on this machine.
4. A marked link whose target exists is a `warning`: the mark is no longer true.
5. A mark after no link that is checked is a `warning`. A comment that starts with `tcw:` and says anything else is one too, since it is likely a misspelled mark. `<!-- tcw-example: … -->` is another word, and is left alone.
6. Within code, a mark is text, as a link is.
7. The check of one object, which a command and the web app make when they save it, reads marks in the same way. The count in 3 below is shown by `tcw validate` only.

### 2. The exit code

`tcw validate --allow dangling-links` exits 0 when every error is a link to something that does not exist (`MISSING`, as in 1.2). They are still printed, as errors. With any other error it exits 1. Exit code 5 of `--remote` stays before both. `dangling-links` is the only value; another is a usage error.

Without the option a dangling link gives 1, as today. So a run without it answers "is all well?", and a run with it "is anything broken?".

### 3. The closing lines

After the findings, and before the count, each check gets one line on standard error, in a fixed order:

```text
configuration: pass
projects: pass (1 unresolved)
stores: pass
files: pass
links: fail (2 errors, 1 warning); 17 known to be missing
taxonomy: skip: a YAML problem in another file stops it
capabilities: skip: a YAML problem in another file stops it
work: pass
jira: skip: needs --remote
```

1. `fail` means at least one error. `pass` means that the check ran and found none; warnings and unresolved findings are counted in brackets. `skip` means that it did not run, and gives the reason.
2. A check that did not cover all it should, such as one that stopped at a project that is not on this machine, is `skip` with that reason, and its findings so far are counted. So are `files` and `links` when a store, a folder or a text was not read, `capabilities` when the taxonomy its records name was not read, `configuration` when the file cannot be read, and `jira` when some of its checks were left out.
3. `links: fail` gains `, allowed` with the option of 2 when nothing else is wrong with them, so that exit code 0 beside an error explains itself.
4. `taxonomy`, `capabilities` and `work` are left out where the project keeps no such store, and `jira` where its work is kept in files.
5. Standard output does not change: one finding on each line, for scripts.

### 4. How it is built

`Finding` gets two fields with defaults: its check, and whether it is a link to nothing. The check is set where `validate` and `collect_findings` gather a group of findings; only `_file_findings`, whose one list holds both files and links in the order of the files, sets it where a finding is made. A check that returns early tells a record of the run its reason. `tcw/locate.py` answers `ERROR`, and not `MISSING`, where a folder on the way to the object cannot be read.

## Autonomous decisions

Two advisers were asked on 2026-12-18: a read-only agent and Codex.

- **The mark is a comment, and there is no list in the configuration.** The agent agreed. Codex wanted a list too, for hundreds of links in files kept as they were imported. The request speaks of 17. A list would not follow a link that moves, and would also silence a new link to the same address.
- **A mark does not cover a project that nobody declares.** Codex said so; the agent would have allowed it. It would hide a misspelled project ID, and the request's links are into a store that is there.
- **An option, and no new exit code.** The agent agreed. Codex held that a run with only dangling links should have a code of its own, since with the option such a run and a clean one both give 0. The request asks to tell a dangling link from a malformed item, which the option does. The closing lines tell it from a clean run. A code of its own would change what a documented 1 means, or need an option as well.
- **The report by check belongs to this item,** as Brian decided at triage. The agent would have split it off. It is always shown, on standard error, so that nothing a script reads changes.

## Abstraction litmus test

No new operation on a backend. A description is a file of the repository in both modes, and where a link leads is asked as today (`resolve_address`). A ticket's text is not read, as today.

## Use cases

- **UC-1:** a project without a mark sees nine lines at most that are new, on standard error.
- **UC-3, UC-4, UC-6:** a link into a project that is not here stays `unresolved`, marked or not. A check that a missing project stops says `skip`, and not `pass`.
- **UC-5, S-3:** the same in Jira mode. The `jira` line says when it was not asked.
- **S-1, S-2:** nothing asks a question, and nothing is particular to one harness.
- **S-6:** the codes keep their meanings, and standard output its form.
- **S-9:** an older TCW takes the comment for text and reports the link as today. No file format changes.
- **Checklist 2 and 7:** nothing is written.

## Acceptance criteria

1. A marked link to nothing, and no other problem: exit code 0, no finding, and `links: pass; 1 known to be missing`.
2. A second link to nothing in the same file, not marked: an error, exit code 1. With `--allow dangling-links`: the same error printed, exit code 0, and `allowed` on the line of `links`.
3. A malformed record beside it: exit code 1 with the option too.
4. A marked link, with and without the option: a malformed address, a 3.x address, a project that nobody declares, and a store that cannot be read stay errors that fail the run. A project that is not here stays `unresolved`.
5. A marked link whose target exists, a mark after no link, a mark after a link with a title, and a misspelled mark: a warning each, with the file and the line.
6. A mark inside code changes nothing, in a fence and in a line.
7. A marked link in a table cell, in a list, in a resource of an object, and in a record kept as front matter counts as in 1.
8. A link whose target is renamed is rewritten and keeps the comment after it.
9. For each early end named under Problem 3, and each case of Design 3.2: the checks that did not run whole say `skip` with the reason, and none of them `pass`.
10. Only warnings, and only unresolved findings: `pass` with their count.
11. Standard output for a project with no mark is byte for byte what it is today. So is the exit code without the option. The one exception: a link to an object behind a folder that cannot be read says so, where it said that there is no such object (4, and Design 4).
12. With `--remote` and a Jira that cannot be reached: exit code 5, with the option too.

## Risks

- A mark can hide a link that should have been mended. It is written by hand, next to the link, and seen in a review.
- A script that reads standard error sees more lines. The guide says that standard output is what scripts read.
