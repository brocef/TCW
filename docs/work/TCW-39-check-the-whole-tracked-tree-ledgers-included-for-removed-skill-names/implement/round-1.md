# Implement round 1 — Check the whole tracked tree, ledgers included, for removed skill names

## What was done

On the branch `fix/removed-names`.

- `tests/test_removed_names.py` looks through every file `git ls-files` lists, without the archives, for the 40 names of skills and commands the plugin no longer has.
- The names are in `tests/removed_names.py`, which three other tests use for the skills 3.0 removed.
- One reader of a skill's front matter, in `tests/skill_files.py`, in place of three.

## Test result

The tests of every changed file: 697 passed. Those that scan the `tests/` folder: 1,025 passed. Both on Python 3.12.13 and 3.14.6. Only tests change, so the full suite is the one CI runs.

## What the plan or the spec got wrong

The request is about `tests/test_skill_lifecycle_parity.py`, which the 3.0 work deleted, and its walk over the disk with it. The spec says what was left to do. Its first text also took a path for no match; one such as `skills/work-stage/SKILL.md` is a dead link, so it is found.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The names are written in a file and not read from git's history, because CI's copy has no history.
- The upgrade guides and the history folder are left out beside the archives the request names: they say what there was.
