# Spec — A manifest entry that places a 3.x or newer copy of a project should say to migrate, not to check the spelling

## Capability changes

Changed (wording only):

- `tcw.capabilities/cli/find-a-projects-folder-from-its-id` — the paragraph
  on a project not found gains: when the manifests read in passing are
  reached and none of their entries leads to the project's folder, but one
  leads to a folder that holds a TCW 3.x copy
  or a newer TCW's copy of that project, the lookup says so and what to do,
  rather than that the project is unknown.

No taxonomy change.

## Reproduction

Run on `main` at `90ce0fb3`, through `FsProjectRegistry.project_folder`, in
throwaway folders: a 4.0 project `app` whose manifest places `sib` at
`../sib`; `sib`, a 4.0 project unrelated to `app` (no parent or child link),
whose manifest places `lib` at `../x/lib`. Nothing else names `lib`, and the
search from `app` does not reach `x/`.

| What `x/lib` holds | Result today |
| --- | --- |
| A 4.0 project `lib` | Found at `x/lib` (correct). |
| A 3.x project: root `tcw-config.yaml` reading `id: lib` | `UnknownProject`: `no project with ID 'lib' is known or found near this one; check the spelling` |
| A newer TCW's project: `.tcw/tcw-config.yaml` with `tcw-version: 99.0.0` and `id: lib` | The same `check the spelling` message. |
| A 3.x project declaring another ID (`id: zzz`) | The same message (correct: that folder is not `lib`). |

`registry.check()` is empty in every row. Expected for rows 2 and 3: the
entry's message, naming the folder, with "run 'tcw migrate' in it" or
"upgrade TCW".

## Problem

The lookup reads, in order, the asking project's family's manifests, then
its search, then the manifests "reached only in passing" — those of projects
the family's entries place, breadth first (`_located_by`,
`tcw/store/project.py:2062-2087`). The last step is in `_answer`,
`tcw/store/project.py:2142-2167`:

```python
answer = replace(self._entry_answer(entries[project_id], base,
                                    record=False), owner=base)
if answer.folder is not None:
    return answer
if answer.problem is None and not_here is None:
    not_here = answer
```

An answer is kept only when it found the folder, or when it has no problem
(the folder is not on this machine). `_entry_answer`
(`tcw/store/project.py:2205-2269`) returns a 3.x copy (`probe.kind ==
"legacy"`, `:2226-2227`) and a copy this TCW cannot read because of its
version (`"version"`, `:2224-2225`, `:2252-2256`) as problems, so both are
dropped exactly as a folder holding some other project is. With nothing
kept, `_answer` falls through to "not named" (`:2194-2197`), and
`project_folder` raises `UnknownProject` with "check the spelling"
(`:1752-1754`); `_walk_for` says the same (`:1160-1162`), and
`tcw project provision <id>` prints its own form of it
(`tcw/provision.py:480-484`).

The dropping is deliberate for a wrong folder (TCW-118's combined review: a
stale entry in an unrelated project's manifest must not stop this project's
lookup). It is wrong for a folder that holds the very project the entry
names, in a form this TCW cannot read: the entry is right, and the person has
a concrete thing to do.

`_entry_answer` already tells the kinds apart, but does not compare a 3.x
copy's ID with the entry's (the `legacy` probe carries the ID,
`tcw/store/project.py:1982-1986`, and nothing reads it).

## Goals

1. An entry read in passing that places the named project at a folder
   holding a 3.x copy, or a copy with a version problem, **declaring the same
   ID**, gives the same message that entry would give in the family's
   manifests: the 3.x wording with "run 'tcw migrate' in it", or the version
   wording ("upgrade TCW", or for an older 4.x format, what `version_problem`
   says).
2. Precedence is unchanged for everything that decides today: the family's
   manifests, the search, and an entry read in passing that finds the folder
   all come first. Among the fallbacks, such a copy comes before "not on this
   machine".
3. An entry read in passing whose folder holds a different project, a 3.x or
   newer copy declaring another ID, nothing, or a manifest with a problem is
   still passed over without being recorded.

## Non-goals

- Entries in the family's own manifests, which already report a 3.x or newer
  copy.
- Comparing a 3.x copy's ID with the entry's in the family's manifests (today
  any 3.x copy there is reported as 3.x). Not asked for; it would change a
  message nobody has reported.
- What counts as a 3.x copy: TCW-171.
- The "no manifest lists it" wording when every in-passing entry is skipped
  (a separate follow-up in TCW-118's list).

## Design

1. `_Answer` gains a field saying whether the entry's folder holds a copy of
   the entry's own project that this TCW cannot read: `copy`, one of
   `"legacy"` or `"version"`, set by `_entry_answer` only when the probe's ID
   equals `entry.id`. Nothing else in `_entry_answer` changes.
2. In `_answer`'s in-passing loop, the first answer with `copy` set is kept as
   a second fallback, beside `not_here`. After the loop: `not_here` today
   wins; now the copy answer wins first, then `not_here`.
3. The copy answer returned carries the message the entry would give in the
   family's manifests, rendered with the manifest's path in front
   (`<manifest>: entry for 'lib' in <manifest> places it at ...`), but it is
   **not recorded** as a registry problem: it is built from
   `_entry_answer(entry, base, record=False)`, its `problem` is the rendered
   text, and its `deferred` stays None, so `_settle` records nothing.
   Recording it would make `tcw validate` stop early for an entry nobody
   uses. `tcw validate` reads the registry's problems once
   (`tcw/validate.py:665`) and then runs lookups of its own, such as the
   store-overlap check's `locate()` (`tcw/validate.py:1015-1021`), which
   catches `ProjectGraphError` and goes on; and `tcw/cli.py:329` asks
   `registry.check()` again after the findings, ending the run there, before
   any note is printed or `--remote` runs, and saying nothing about why. A
   problem recorded by such a late lookup would end the run that way. Later
   `require_valid()` calls (`tcw/work/open.py:101`, `tcw/config.py:1080`)
   would fail the same way.
4. Where the lookup is for a graph link — a parent or child named in a
   configuration, followed by `_follow` (`tcw/store/project.py:1167-1189`) —
   the failure must still be reported, or `tcw validate` would say nothing
   about a parent it cannot read. `_follow` today treats a problem answer as
   already recorded (it only calls `_settle`), so the answer carries the
   unrendered pair in a new field, `link_problem: tuple | None` (the manifest
   path and the message), and `_follow` records it after `_settle`. For a
   newer copy in an ancestor or outside role, `_follow` already reads the
   copy through `answer.unreadable` (`:1174-1176`) and records the version
   gap there, so `link_problem` is used only on the problem branch.
5. `project_folder` then raises `ProjectGraphError` with the entry's message
   (`:1748-1750`), and `tcw project provision <id>` prints it through its
   existing `ProjectGraphError` branch (`tcw/provision.py:485-487`). No
   caller of `project_folder` changes; `_follow` is the one place that
   records.

### Dependencies on other items

TCW-171 narrows what is a 3.x copy (a root `tcw-config.yaml` naming an
`id`); this item's 3.x case relies on the copy's ID, which TCW-171 keeps.
Either order works; if TCW-171 lands first, a root file without an `id` is
no longer a copy at all, which is what Goal 3 wants anyway. Both change
`_entry_answer`, so the second to land rebases.

## Abstraction litmus test

No operation is added or changed. The lookup is project resolution on disk,
outside the model and the backend interface, and behaves the same for both
backends.

## Use cases

- **UC-4 (many repositories and a planning workspace)** and **UC-8 (several
  families on one machine)**: where entries reached in passing occur, since a
  sibling repository's manifest names projects outside this family. A sibling
  that has migrated while the project it places has not now produces advice
  instead of "check the spelling".
- **S-9 (upgrades, mixed versions)**: a family partway through the 3.x to 4.0
  migration, or with one project on a newer TCW, is exactly this case. The
  requirement "refuse it with a message saying what to do" now holds for
  entries read in passing too.
- **UC-1**: no cost; manifests read in passing are already read only when
  nothing else finds the project.

Checklist: (1) changes only the answer when nothing else finds the project;
(2) touches no files; (3) reads the same manifests as today; (4) same for
both backends; (5)-(7) not affected; (8) no cost; (9) no format change;
(10) tests use the in-passing layout above, with both copies.

## Acceptance criteria

All with the layout of the Reproduction.

1. `x/lib` a 3.x copy declaring `lib`: `project_folder("lib", app)` raises
   `ProjectGraphError` whose text is
   `<sib manifest>: entry for 'lib' in <sib manifest> places it at <x/lib>, which is <LEGACY_PROJECT>`
   (paths resolved).
2. `x/lib` a 4.0 copy with `tcw-version: 99.0.0`: `ProjectGraphError` whose
   text contains `places it at <x/lib>` and `upgrade TCW`.
3. `x/lib` a 3.x copy declaring `zzz`: `UnknownProject` with "check the
   spelling" (unchanged).
4. Precedence: a second unrelated sibling `sib0`, placed by `app`'s manifest
   before `sib`, whose manifest places `lib` at a folder not on this machine;
   with `x/lib` a 3.x copy: the 3.x message of criterion 1 (the copy wins
   over "not on this machine"). With `x/lib` a 4.0 `lib` and `sib0`'s entry
   pointing at a 3.x copy: found at `x/lib` (finding wins over a copy).
5. A 4.0 `lib` the search from `app` finds (next to `app`), with `sib`'s entry
   still pointing at a 3.x copy: found next to `app`, and `check()` is empty
   (the search decides; the in-passing manifest is never consulted).
6. `tcw project path lib` in `app` with the layout of criterion 1 exits 1
   and prints criterion 1's message, not "check the spelling".
7. The existing in-passing tests in `tests/test_manifest_cousins.py` still
   pass, among them
   `test_a_stale_entry_in_an_unrelated_manifest_never_overrules_the_search`
   and `test_a_wrong_entry_reached_in_passing_is_passed_over_for_a_right_one`
   (TCW-118's combined review), and the full suite passes with bare `pytest`.
8. An entry that is not used does not stop `tcw validate`: with the layout of
   criterion 1, `app` naming no link to `lib`, and a store setting in `app`
   that makes the store-overlap check look up `lib` (or, failing a natural
   way to reach that lookup, a direct `project_folder("lib", app)` call
   before `check()` in a unit test), `registry.check()` stays empty, and
   `tcw validate` in `app` runs to the end: it prints its notes and exits 0.
9. A graph link still reports it: with `app` naming `lib` as a parent and the
   layout of criterion 1, `FsProjectRegistry.check()` holds criterion 1's
   message, and `tcw validate` in `app` exits 1 with it.

## Risks

- **A newly recorded problem.** With `lib` a parent of `app`, `tcw validate`
  in `app` now reports the 3.x copy as an error naming `sib`'s manifest
  (recorded by `_follow`, Design 4), where today it reports `lib` as not
  found. That is the point, and matches
  what the search does with a 3.x copy, but the error names a file in another
  project; the message says which entry and which folder, so the person can
  tell.
- **Precedence between two fallbacks** is a judgement: a copy present here is
  firmer evidence than a folder that is absent, so it comes first (the
  request's assumption). A reviewer could prefer "not on this machine"
  first; the cost of either is only which advice is printed.

- **A lookup that is not a graph link raises but records nothing.** If some
  caller other than `_follow` relied on the registry recording a lookup's
  failure, it now gets only the exception. Today no caller does for answers
  read in passing (they were never recorded), so nothing is lost.

## Autonomous decisions

- Should the in-passing copy answer be recorded as a registry problem? / Opus advisor: no, for lookups that are not graph links; recording makes `tcw validate` stop early (late lookups such as the store-overlap `locate()`, `tcw/cli.py:329`, later `require_valid()`), so return it unrecorded and raise `ProjectGraphError` with the migrate or upgrade message / Codex: an entry that is not used must not fail validate / chosen: unrecorded, with `_follow` recording it for graph links (Design 3-4) / why: both advisors agreed; the code showed `_follow` does not record a problem answer itself, so it gets the one explicit recording.

## QA plan (to post)

QA plan

Product change in the request: an entry reached in passing that places a
3.x or newer copy of the very project it names says what to do.

1. **A 3.x copy reached in passing.** Make TCW 4 projects `app` and `sib`
   side by side. Give `app` a `.tcw/tcw-manifest.yaml` holding
   `tcw-version: 4.3.0` and a `projects:` mapping with the one entry
   `sib: ../sib`, and give `sib` one of the same form whose `projects:`
   mapping has the one entry `lib: ../x/lib` (a manifest without the
   `tcw-version` line and the `projects:` mapping is refused). At `x/lib`
   put only a file `tcw-config.yaml` holding `id: lib`. Run
   `tcw project path lib` in `app`.
   Expected: exit 1, a message naming `x/lib` as a TCW 3.x project and saying
   to run `tcw migrate` in it; no "check the spelling".
2. **A newer TCW's copy reached in passing.** As in 1, with `x/lib` holding a
   `.tcw/tcw-config.yaml` with `tcw-version: 99.0.0` and `id: lib`. Expected:
   exit 1, a message naming `x/lib` and saying to upgrade TCW.
3. **Unchanged: a copy of a different project.** As in 1, with
   `x/lib/tcw-config.yaml` holding `id: zzz`. Expected: "check the spelling",
   as today.

4. **An unused entry does not fail validate.** With the layout of 1 (and no
   link from `app` to `lib`), run `tcw validate` in `app`. Expected: it
   finishes as it does without the `x/lib` folder: exit 0, its usual notes
   printed, no message about `x/lib`.
5. **A parent link still reports it.** Add `lib` as a parent of `app` in
   `app/.tcw/tcw-config.yaml` and run `tcw validate` in `app`. Expected: exit
   1 with the message of 1, naming `sib`'s manifest and `x/lib`.

Environment: any machine with this build of `tcw`; no accounts. Not tested
by hand: the order between several entries read in passing, which the
automated tests cover.
