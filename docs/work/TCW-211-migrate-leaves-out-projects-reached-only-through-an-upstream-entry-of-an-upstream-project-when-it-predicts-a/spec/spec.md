# Spec — Read the projects above an upstream project when migrate predicts a load order

## Capability changes

None. The record of `tcw migrate` does not say how far it looks.

## Reproduction

Run on 2026-12-19, main at 28ee56f97. Four 3.x projects, each passing its capabilities on: `app` has the upstreams `under` and `hi`; `under` has the upstream `wide`; `wide` has the upstream `hi`. `tcw migrate` in `app` first, then in the others:

- The first run says nothing of `wide`, and writes the parents `under`, `hi`.
- Once all are migrated, `tcw validate` in `app` warns: "no order keeps every project's own order of parents", and asks for `hi`, `under`.

With `app` migrated last, the run writes `hi`, `under` itself.

A second symptom, in the same setup with taxonomies: `app` extends `under`, `under` extends `wide`, and only `wide` has the term `till`. A term of `app` has `relatesTo: [till]`. TCW 3.0.2 validates `app` without an error, since it read what `under` extends. `tcw migrate` on main writes `app.taxonomy/till`, which does not exist. When `under` has a `till` too, TCW 3.0.2 refuses the reference as ambiguous, and main writes `under.taxonomy/till` without a word.

## Problem

TCW 3's lookup of a related project read nothing above one it reached across an `upstream` entry. Only its taxonomy store went further, along `extends`. `tcw migrate` walks the family in the same way (`_walk` in `tcw/migrate/family.py`). In TCW 4 an `upstream` entry is a parent link, which is followed like any other. So the run computes the load order of a converted project without the projects above its upstreams' upstreams. It then misses a conflict, reports one that is none, or keeps a list that it would reorder. It also cannot find a term that TCW 3 read from such a project.

## Goals

- The load order that a run works with is the one TCW 4 uses once the family is migrated.
- A run names each project that is still 3.x and that TCW 4 will meet (A8).
- A taxonomy reference to a term of such a project names that project.

## Non-goals

- What a reference or an `extends` entry may name. TCW 3 could not name such a project, and a run still refuses it (B14).
- Predictions that are wrong for another reason: TCW-210, TCW-212 and TCW-213.
- The answer that depends on which project is asked for first, TCW-264.

## Design

1. Where the walk of TCW 3 ends without finding a project, a second walk starts. It goes from each project reached across an `upstream` entry to the projects that one will have as parents, and to theirs. It does not look at children: from the project being migrated, TCW 4 goes from a project above only further up. It also goes on from a project that the first walk placed and did not follow. The projects above the migrated one are gone through first. What is above the others, such as the upstream of a child, counts only for the load order of that child: a reorder that changes it is not made. It never places a project that is above the migrated one.
2. What it finds is kept apart from what TCW 3 reached (`Family.above`). `quiet`, which asks for a project that a conversion can do without, looks there, and so does the step that writes a manifest entry for a project that only a reference names (TCW-263). That step now also takes a reference that was written in full by hand, as the message of B10 asks. Where a conversion must read a project, the second walk is not used: such a project never stops a run by not being on this machine, and neither does one that is reached only through it, or that it extends. A project that is above the migrated one, and that a manifest there places at a missing folder, still stops the run, also when the upstream of a child places it rightly: TCW 4 does not look there. The same holds for a project that the run reads only while it follows the parents of a project already on TCW 4.
3. It goes only as far as the project asked for, like the first walk. An entry whose folder holds nothing leaves the project to the next entry that names it, also when the first walk met that entry.
4. **When a reorder is safe.** A list of parents is reordered only when that changes no value. The rule compared the whole load order. A project that passes nothing has no value to give, wherever it stands, and now that more such projects are known, they would hold back more reorders. The rule now compares, for each axis, the order of the projects that pass it.
5. **Whose term a reference names.** A project that is already on TCW 4 does not say whether a parent that passes everything was an `extends` entry. So a reference is first read as TCW 3 read it with the projects it surely read. Only when neither these nor the project itself have the term are the others asked. A listed child is taken only when no project has the term. This holds for taxonomy alone: for capabilities, TCW 3 read only the projects that the project itself extends. It also corrects the same fault where the first walk reaches the project.
6. A8 names a far project only when TCW 4 will read it for the project being migrated.

**What can now stop a run that went through before**, each time because TCW 3 refused the same thing or TCW 4 will:

- A short reference that TCW 3 refused as ambiguous (B10), in place of a silent choice.

    The other way round, one such stop is lost. Where a project on TCW 4 had extended its own parent and both have the term, its file does not show that TCW 3 refused the reference. The run takes the project's term, not its parent's. D1 says in the same run that it is not known whether TCW 3 passed the parent's terms.

- A reference such as `wide/till`, when a project that TCW 3 surely read has a term folder `wide`, and a project `wide` that it may have read has the term `till` (B10). The same when both projects are ones that it may have read. The files no longer say which of the two TCW 3 read, and main chose `wide` without a message. The message names both. A top-level term folder `wide` in a project on the way would show that TCW 3 did not read `wide` there, since it refused such a folder. The run does not go by that, because the folder may have been added after that project was migrated. When two projects that TCW 3 surely read have the folder, the run takes the term of `wide`: otherwise TCW 3 would have refused the reference.
- A loop of parent links further up (B4). TCW 4 refuses it in every project below. The message now says that a parent, upstream or extends entry can be what makes the loop.
- A project on TCW 4 further up whose manifest cannot be used (B5), or whose manifests place a parent of it at two folders (B20). These are the rules of TCW-218, TCW-166 and TCW-261.

## Abstraction litmus test

No operation is added or changed. `tcw migrate` converts files of a repository.

## Use cases

- **UC-3, UC-4:** families with several levels of upstream libraries, migrated one project at a time in any order.
- **UC-6:** a far project that is not on this machine is left out, as before, and stops nothing.
- **S-9:** a project that was migrated already is not changed. `tcw validate` says what to reorder there.

## Acceptance criteria

1. The reproduction: the first run writes `hi`, `under` and names `wide` (A8), and `tcw validate` reports nothing once all are migrated.
2. In random families, the order that a run names is the one that `tcw validate` names after all are migrated, at least as often as on main, and no single run is worse. Fewer of them end with a warning. One that ends with a warning only now is one where main changed which project wins.
3. A far project that is not on this machine stops nothing.
4. The second symptom: the reference becomes `wide.taxonomy/till`, with a manifest entry where TCW 4 would not find `wide`. The ambiguous one stops the run with B10, and one with a term of a project that TCW 3 need not have read does not.
5. An entry for a missing folder does not hide the project when another entry places it.
6. Every other test of `tcw migrate` passes. The one of TCW-165 whose family no longer has a conflict gets another expected result.

## Risks

- A run reads more projects, so a fault in one of them can show.
- TCW 4 asks the manifests of all ancestors in load order, also of those that pass nothing. Where two of them place one project at different folders, a reorder can change which is asked first. That takes manifests that disagree, and a project on TCW 4 with no entry of its own for that project.
- Found and left: a chain of 300 upstream projects ends in Python's recursion limit. One of 120 takes under two seconds.
