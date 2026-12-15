# Spec — Another tool's root tcw-config.yaml in a checkout is taken for a TCW 3.x project

## Capability changes

Changed (wording only; no capability is added or removed):

- `tcw.capabilities/cli/validate-a-project` — the warning about "a TCW 3.x
  `tcw-config.yaml` left at the root of a TCW 4 project" fires only for a
  file that looks like a 3.x configuration (Design 1).
- `tcw.capabilities/cli/migrate-a-tcw-3-x-project-to-tcw-4` — says what a
  3.x project is: a folder whose root `tcw-config.yaml` names a project `id`.
  Every other command refuses such a folder; a folder whose root file of that
  name holds something else is not a TCW project at all.

No taxonomy change.

## Reproduction

Run on `main` at `90ce0fb3`, in throwaway folders, through
`FsProjectRegistry` and the `tcw` command.

1. A 4.0 project `app` whose manifest places `other` at `../other`, where
   `other/` holds only a root `tcw-config.yaml` reading `theme: dark`.
   `project_folder("other", app)` fails with:
   `entry for 'other' in .../app/.tcw/tcw-manifest.yaml places it at .../other, which is a TCW 3.x project (tcw-config.yaml at its root, no .tcw/ folder); run 'tcw migrate' in it to move it to TCW 4`.
   Expected: the entry names a folder that is not a TCW project.
2. The same with the root file holding a YAML list (`- a`): the lookup fails
   with `places it at .../other, whose .tcw/tcw-config.yaml cannot be read: config must be a mapping`.
   No `.tcw/tcw-config.yaml` exists there; the file read was the root one.
   When `app` also names `other` as a parent, `tcw validate`'s graph check
   reports, besides that, `.../other: is a TCW 3.x project ...; run 'tcw migrate' in it`.
   So the ticket's wording ("cannot be read", naming the wrong file) is
   reached by a plain manifest entry, not only from a linked worktree as the
   request's assumption guessed; the request's own observation (a 3.x
   report) is the second message, from the parent-link reading.
3. From a linked worktree (F:94's setup): repositories `m/p` and `m/e`, `p`'s
   manifest placing `e` at `../e`, a linked worktree of `p` at `k/p`, and at
   `k/e` a checkout of some other repository holding a root
   `tcw-config.yaml` with `theme: dark`. `tcw project path e` run in `k/p`
   exits 1 with `places it at .../k/e, which is a TCW 3.x project ...`.
   Expected: `.../m/e`, the folder the path names beside the main checkout,
   exit 0, since nothing at `k/e` is a TCW project. With a list in that file
   it exits 1 with the "whose .tcw/tcw-config.yaml cannot be read" message.
   With `id: e` in it, it reports a 3.x project, which is right and stays.
4. Working folder: inside 4.0 project `app`, a subfolder `tools/` holding a
   root `tcw-config.yaml` with `theme: dark`. `tcw project info` run in
   `tools/` exits 1: `.../app/tools is a TCW 3.x project ...; run 'tcw migrate' in it`.
   Expected: the command runs for `app`.
5. `tcw validate` in `app` with a root `tcw-config.yaml` holding
   `theme: dark` warns `tcw-config.yaml: a TCW 3.x configuration file at the
   root of a TCW 4 project; TCW 4 reads .tcw/tcw-config.yaml only, so delete
   this one`, telling the person to delete another tool's file.

## Problem

TCW 4 decides that a folder is a TCW 3.x project from the existence of a
root file named `tcw-config.yaml` alone, in seven places, none of which looks
at what the file holds:

| Place | Code | What it does with any root `tcw-config.yaml` |
| --- | --- | --- |
| The search's and an entry's probe | `tcw/store/project.py:1955-1986` (`_probe`, `_probe_text`) | Any file that parses as a mapping is `legacy`; one that does not is `unreadable`, and `_entry_answer` then names `SENTINEL` (`:2238-2239`), the `.tcw/` file, though the root file was read. |
| Whether a path's target declares a project | `tcw/store/project.py:268-277` (`_declares_a_project`) | Counts it, which decides whether a relative path leaving a linked worktree is read where it lands (`:1476`, `:1858`) and whether a worktree's copy is used (`:1506`). This is reproduction 3. |
| Reading a config the graph follows | `tcw/store/project.py:1235-1242` (`_read_config`) | Records `is a TCW 3.x project`. |
| `TCW_PROJECT_<ID>` | `tcw/store/project.py:1429-1433` | Says the variable `names a TCW 3.x project`. |
| The working folder's project | `tcw/project_files.py:96-115` (`find_marker`), used by `find_project_root` and `refuse_legacy_project` (`tcw/store/fs.py:325-345`) and by `tcw migrate` (`tcw/migrate/cli.py:38-41`) | Stops the walk there and refuses every command. This is reproduction 4. |
| `tcw validate`'s leftover-file warning | `tcw/validate.py:618-619` | Warns, telling the person to delete it. This is reproduction 5. |
| Provisioning a clone | `tcw/store/fs.py:4471-4473` | Says the clone holds a 3.x project. |

A 3.x project always names its `id`: TCW 3.x refused a configuration without
one (`git show v3.0.2:tcw/store/project.py`, `_read_config`, lines 593-599:
"missing project id"), and `tcw migrate` blocks on one without it (B15,
`tcw/migrate/config.py:191`). So a file without an `id` was never a project
any TCW could run.

## Goals

1. A root `tcw-config.yaml` counts as a TCW 3.x project only when it looks
   like one, by one test shared by every place in the table above.
2. A folder whose root `tcw-config.yaml` fails that test is treated exactly
   like a folder without one.
3. Where TCW reports that a project's configuration file cannot be read, the
   message names the file that was read.
4. A real 3.x project is still reported as one everywhere it is today, with
   the advice to run `tcw migrate`.

## Non-goals

- How `tcw migrate` reads a related project, which copies 3.x's own reading
  (`holds_project`, `tcw/migrate/legacy.py:829-831`; `read_member` and
  `declared_id`, `tcw/migrate/family.py:84-98`, `:200-209`). 3.x counted any
  root file there, and migrate must place projects as 3.x did.
- Merging the three near-identical "does this folder hold a project" checks
  (`_declares_a_project`, `holds_project`, `find_marker`): a separate
  follow-up. This change makes two of them share the new test.
- A file of another tool that happens to name an `id` (Risks).

## Design

### 1. The test

A root `tcw-config.yaml` is a **3.x configuration** when it can be read as
UTF-8, parses as YAML (with the duplicate-key loader every other config read
uses), its top level is a mapping, and that mapping has the key `id` with a
non-empty string value. The value is not checked against the project-ID
rules: a 3.x file with a badly spelled ID is still a 3.x project, and is
reported as one with the advice to migrate.

Anything else — a missing `id`, a non-string `id`, a list, a scalar, invalid
YAML, a file that is not UTF-8 or cannot be read — is **not** evidence of a
3.x project, and the folder is treated as if the file were not there.

One function in `tcw/project_files.py`, beside `LEGACY_SENTINEL`, answers it
for a folder, and one answers it for an already-parsed mapping (the probe
already holds the text). A folder named `.tcw` is never a 3.x project, as
`find_marker` already says (`tcw/project_files.py:104-106`).

Why the `id`, rather than "has a `projects:` or a store section", as the
ticket suggested: every 3.x project had an `id` (Problem), while `projects:`,
`work:`, `taxonomy:` and `capabilities:` were each optional in 3.x, and a key
such as `work:` is common in other tools' files.

### 2. Every place uses it

Each row of the Problem table calls the test instead of `is_file()`:

- `_probe_text` for the root file: a 3.x configuration is `legacy` with its
  ID, as today; anything else is `none`. A root file that cannot be read is
  `none` as well (no longer `unreadable`).
- `_declares_a_project`, `_read_config`, the `TCW_PROJECT_<ID>` check,
  `tcw validate`'s leftover-file check and provisioning's clone check: true
  only for a 3.x configuration.
- `find_marker`, the walk up from the working folder: as Design 4 says,
  which adds a third answer for a root file that cannot be read, and keeps
  the old test for `tcw migrate`'s own search.

So, in reproduction 1 and 2, the entry's folder "is not a TCW project: it
holds files and no .tcw/tcw-config.yaml" (the existing wording,
`tcw/store/project.py:2230-2231`); in 3 the path is read beside the main
checkout and finds `m/e`; in 4 the command runs for `app`; in 5 there is no
warning.

### 3. The unreadable message names its file

`_Probe` records the file it read, and `_entry_answer`'s "cannot be read"
wording names that file instead of the constant `SENTINEL`. After Design 2
only `.tcw/tcw-config.yaml` can be `unreadable`, so the text does not change
today; the point is that it cannot name the wrong file again.

### 4. The working-folder walk, and `tcw migrate`'s own search

`find_marker` (`tcw/project_files.py:95-114`) serves two kinds of caller,
which need different answers.

**Every command but `tcw migrate`** (`find_project_root` and
`refuse_legacy_project`, `tcw/store/fs.py:327-346`). For each folder the walk
reaches, a root `tcw-config.yaml` gives one of three answers:

- a 3.x configuration (Design 1): the walk stops there and the command is
  refused with `legacy_message`, as today;
- a file that cannot be read, is not UTF-8, or is not valid YAML: the walk
  stops there too, and the command is refused with a message naming that
  file and saying it cannot be read, so the person can repair or remove it.
  The walk does not go on past it to an enclosing project, because such a
  file may be a damaged 3.x configuration, and acting on the enclosing 4.0
  project instead would act on the wrong project (the reason
  `find_project_root`'s docstring, `tcw/store/fs.py:331-334`, gives);
- a file that parses but is not a 3.x configuration (no `id`, a non-string
  `id`, a list, a scalar): not a TCW project; the walk goes on to the parent
  folder.

`find_marker` returns a new kind, `UNREADABLE`, beside `V4` and `V3`, for the
second case; `find_project_root` returns None for it as it does for `V3`, and
`refuse_legacy_project` raises the "cannot be read" message for it.

**`tcw migrate`** (`tcw/migrate/cli.py:38-41`) keeps the old test: the
nearest folder holding `.tcw/tcw-config.yaml`, or holding any root
`tcw-config.yaml`, whatever it contains. `find_marker` takes a keyword,
`any_root_file=True`, which only migrate passes. So `tcw migrate` run in a
folder whose root file has no `id` still targets that folder and reports its
blocker B15 ("has no id", `tcw/migrate/config.py:191`), telling the person
what to add; it never walks past that folder and migrates an enclosing
project instead. Run in a subfolder holding another tool's file, migrate also
targets that subfolder and reports B15 rather than acting on the enclosing
project; that is the intended answer, since migrate must never guess which
project was meant.

### Dependencies on other items

- TCW-169 changes the same function (`_entry_answer`) and relies on a 3.x
  copy's probe carrying its ID, which Design 1 keeps. No order is required,
  but landing this item first means TCW-169's tests run against the narrower
  meaning of "3.x copy".
- TCW-166 moves the worktree path rule that calls `_declares_a_project` into a
  shared function. It does not change the rule, so either order works; the
  second to land rebases over the first.

## Abstraction litmus test

No operation is added or changed. "Is this folder a 3.x project" is part of
locating a project on disk, which sits in the code that resolves projects
(`tcw/store/project.py`, `tcw/project_files.py`), not in the model or the
backend interface. It is the same for the files and the Jira backend.

## Use cases

- **UC-1 (a single project).** A root `tcw-config.yaml` of another tool in
  the project or a subfolder no longer refuses commands or draws a warning.
  Cost: when a folder TCW walks through holds a root `tcw-config.yaml`, that
  file is now read and parsed (once per command for the working folder, and
  once per probed folder, which the probe already did).
- **UC-3 (monorepo).** A package folder carrying another tool's
  `tcw-config.yaml` no longer hides the enclosing 4.0 project from commands
  run in it.
- **UC-4 (many repositories).** The F:94 case: a relative path leaving a
  linked worktree that lands in another repository's checkout is read beside
  the main checkout unless something there is a TCW project.
- **S-4 (worktrees).** As UC-4; a real 3.x copy on the worktree's side is
  still the one reported (`test_a_3x_copy_where_a_worktrees_path_lands_is_reported_not_the_mains`
  keeps passing).
- **S-9 (upgrades).** A real 3.x project is still refused everywhere with the
  advice to migrate. A 3.x file with no `id`, which 3.x itself refused, is
  now "not a TCW project" instead of "a 3.x project".
- **S-10 (things TCW does not own).** A new expected bullet: another tool's
  file named `tcw-config.yaml` at a folder's root is not a TCW project. Added
  to `docs/development/use-cases.md` in this change.

Checklist: (1) it changes where TCW looks — covered above; (2) it touches no
one's files; (3) it changes which folders the graph reads as 3.x; (4) the
same for both backends; (5)-(7) not affected; (8) UC-1 cost above; (9) no
format or key change; (10) tests cover a plain entry, a parent link, a linked
worktree landing in another checkout, the working folder, `validate` and
`TCW_PROJECT_<ID>`.

## Acceptance criteria

Each "another tool's file" below is a root `tcw-config.yaml` holding
`theme: dark`; "a list file" holds `- a`; "a 3.x file" holds `id: <the ID>`.

1. A manifest entry placing `other` at a folder holding only another tool's
   file: the lookup fails with a message containing
   `which is not a TCW project: it holds files and no .tcw/tcw-config.yaml`,
   and not containing `3.x`. The same with a list file.
2. The same with a 3.x file: the message still ends with `which is ` followed
   by `LEGACY_PROJECT` (unchanged).
3. With `app` naming `other` as a parent, `FsProjectRegistry.check()` holds
   no message containing `3.x` for another tool's file or a list file.
4. Reproduction 3, from the linked worktree `k/p`: with another tool's file,
   and with a list file, at `k/e`, `tcw project path e` exits 0 and prints
   the main checkout's `m/e`. With a 3.x file there, it exits non-zero naming
   `k/e` and `tcw migrate` (unchanged).
5. Reproduction 4: `tcw project info` in a subfolder holding another tool's
   file exits 0 and names the enclosing project. With a 3.x file there, it
   exits 1 with `legacy_message` (unchanged).
6. `tcw validate` in a 4.0 project with another tool's file at its root
   prints no `LEFTOVER_LEGACY_FILE` warning; with a 3.x file, it does
   (unchanged).
7. `TCW_PROJECT_OTHER` naming a folder holding only another tool's file
   reports `names a directory with no .tcw/tcw-config.yaml`; naming a folder
   with a 3.x file, `names a TCW 3.x project` (unchanged).
8. No message from the lookup contains `whose .tcw/tcw-config.yaml cannot be
   read` for a folder that has no `.tcw/tcw-config.yaml` (checked with a list
   file, and with a root file that is invalid YAML).
9. Reproduction 4 with a root file in `tools/` that is invalid YAML (and,
   separately, one that is not UTF-8): `tcw project info` in `tools/` exits 1
   with a message naming `.../tools/tcw-config.yaml` and saying it cannot be
   read; it does not describe `app`.
10. `tcw migrate --dry-run` run in a folder whose root `tcw-config.yaml`
    holds `theme: dark`, inside a 4.0 project: it targets that folder (not the
    enclosing project) and reports blocker B15, `has no id`.
11. The full suite passes with bare `pytest`, as CI runs it.

## Risks

- **Another tool's file that names an `id`.** Still taken for a 3.x project.
  The test cannot tell the two apart without guessing at other keys; the
  advice then reaches a person who can see it is wrong, and it is an error,
  never a wrong folder.
- **A broken 3.x project.** A 3.x root file with invalid YAML, or no `id`,
  is now "not a TCW project" rather than "a 3.x project" in the lookups of
  related projects. 3.x itself refused such a file, and `tcw migrate` blocks
  on it (B15), so the person had to repair it either way. In the working
  folder, a root file that cannot be read or parsed stops the walk and is
  refused by name (Design 4), so a damaged 3.x project is never passed over
  for an enclosing 4.0 project. One that parses but has no `id` is passed
  over, and the walk may reach an enclosing 4.0 project. Accepted: that file
  is not one any TCW could run, and `tcw migrate` run in its folder still
  finds it and reports B15.
- **Tests that write a 3.x fixture without an `id`.** `tests/test_run_in_folder.py:116-119`
  (`_three_x`, `version: 1`) is one; the plan updates each such fixture.

## Notes

The two claims in the ticket were checked separately: the first reproduces as
worded; the second ("cannot be read", naming a file that does not exist)
reproduces too, and through a plain manifest entry, so it is not only a
linked-worktree case.

## Autonomous decisions

- Should `tcw migrate`'s own search use the new test? / Opus advisor: no, keep the old test (any root file) so B15 can still be reported and migrate never runs on an enclosing project / Codex: same, keep an explicit migration-target path that diagnoses the root file / chosen: keep the old test behind `any_root_file=True` (Design 4) / why: both advisors agreed, and passing over a folder migrate was asked to convert would convert the wrong project.
- What should the working-folder walk do with a root file that cannot be read or parsed? / Opus advisor: stop and refuse, naming the file; a file that parses with no `id` is not a project / Codex: gave no separate answer on this point / chosen: as Opus said (Design 4) / why: a damaged file may be a 3.x project, and walking past it would act on the wrong project.

## QA plan (to post)

QA plan

Product changes in the request, one scenario each:

1. **Another tool's `tcw-config.yaml` is not taken for a TCW 3.x project.**
   Make a TCW 4 project `app` and, beside it, a folder `other` holding a file
   `tcw-config.yaml` with the single line `theme: dark`. Add
   `other: ../other` to `app/.tcw/tcw-manifest.yaml` under `projects:`. Run
   `tcw project path other` in `app`. Expected: exit 1 with a message saying
   the folder is not a TCW project (it holds files and no
   `.tcw/tcw-config.yaml`); no mention of TCW 3.x or `tcw migrate`.
   Then create `app/tools/tcw-config.yaml` with `theme: dark` and run
   `tcw project info` in `app/tools`. Expected: it describes `app`.
   Then put `theme: dark` in `app/tcw-config.yaml` and run `tcw validate` in
   `app`. Expected: no warning about a 3.x file. Remove `app/tcw-config.yaml`
   afterwards.
2. **A file that is not a 3.x configuration is treated as no project.** As in
   1, with `other/tcw-config.yaml` holding `- a` (a list). Expected: the same
   "not a TCW project" message, and no message saying
   `.tcw/tcw-config.yaml cannot be read`.
3. **A real 3.x project is still reported.** As in 1, with
   `other/tcw-config.yaml` holding `id: other`. Expected: exit 1 saying it is
   a TCW 3.x project and to run `tcw migrate` in it.

4. **A damaged file in the working folder is refused by name.** Replace
   `app/tools/tcw-config.yaml` with the text `id: [x` (invalid YAML) and run
   `tcw project info` in `app/tools`. Expected: exit 1 naming
   `app/tools/tcw-config.yaml` and saying it cannot be read; it does not
   describe `app`.
5. **`tcw migrate` still diagnoses a root file without an id.** Put
   `theme: dark` back in `app/tools/tcw-config.yaml` and run
   `tcw migrate --dry-run` in `app/tools`. Expected: it reports blocker B15,
   that the file has no id, and changes nothing in `app`.

Environment: any machine with this build of `tcw` and git; no accounts.
Not tested by hand: the linked-worktree case (two repositories and a
worktree), which the automated tests cover.
