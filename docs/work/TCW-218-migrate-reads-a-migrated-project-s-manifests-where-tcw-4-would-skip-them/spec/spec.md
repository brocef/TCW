# Spec — Migrate reads a migrated project's manifests where TCW 4 would skip them

## Capability changes

None. `cli/` records do not describe how `tcw migrate` predicts a placement.

## Problem

`tcw migrate` predicts where TCW 4 will place the projects that an already migrated relative names. `manifest_layers_4` (`tcw/migrate/family.py`) reads that relative's two manifests for it, and differs from TCW 4 (`FsProjectRegistry._manifests_of`, `tcw/store/project.py`) in two rules:

1. When either manifest has a problem, TCW 4 uses neither, and a lookup that would consult them fails. Migrate uses the entries of the one that has none.
2. With `TCW_NO_PERSONAL_CONFIG` set, TCW 4 reads no personal manifest. Migrate reads it.

So migrate can read another copy of a project than TCW 4 will, and convert by it without a word.

## Goals

Migrate places a project from a relative's manifests only where TCW 4 does, and stops where TCW 4 fails.

## Non-goals

- `clone_entries`, which asks what the personal manifest of the project itself already holds before it writes there. It has to see the file whatever the variable says.

## Design

1. `manifest_layers_4` takes each file as `_manifests_of` does: a missing file is no layer; a file that cannot be read, is not UTF-8, is not YAML, repeats a key, or that `parse_manifest` finds a problem in, makes the whole answer that problem, with the file's name. It leaves out the personal file when `personal_files_skipped()` says so.
2. In a lookup that TCW 4 would fail (the asking project's own manifests, or those of its family), migrate records blocker B5 with the file and the problem, once for each project that names others, and does not place the projects it names. The run does not guess, as with B20: what the mended manifest will say is not known.
3. In a manifest reached only in passing, the problem is passed over, as TCW 4 passes it over.
4. `_settle`, which weighs manifests against one another, gives one with a problem no say: the lookup that consults it has already stopped the run. `plan_manifests`, which asks whether a manifest overrules the search, takes one with a problem as if it did, and writes the active project's own entry. That entry is read first, so it is right whatever the mended manifest says. (Corrected at review: a relative that names no project has no lookup that could stop the run.)
5. `clone_entries` reads the personal manifest with its own reading, whatever the variable says, and stops with B3 when an entry belongs in one that has a problem.

## Abstraction litmus test

No operation is added or changed. The migration is of a filesystem project's own files.

## Use cases

- **UC-3, UC-4:** a family migrated one project at a time is where an already migrated relative is read.
- **S-9:** nothing in a file's format changes.
- **Other cases:** a project without relatives reads no manifest of another.

## Acceptance criteria

Each is checked against TCW 4's own registry in the same layout.

1. A relative whose personal manifest has a problem and whose shared one places the project: TCW 4's lookup fails, and migrate stops with B5 naming the personal manifest. The same with the two exchanged.
2. A problem in the manifest of that relative's parent: the same.
3. A manifest reached only in passing that has a problem: passed over by both.
4. With `TCW_NO_PERSONAL_CONFIG=1`, where the two manifests place the project at two folders, both take the shared one's. Without it, both take the personal one's.
5. `clone_entries` does not write over an entry of the personal manifest when the variable is set.
