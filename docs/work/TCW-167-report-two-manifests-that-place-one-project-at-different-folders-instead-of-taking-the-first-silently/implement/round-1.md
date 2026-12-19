# Implement round 1 — Report two manifests that place one project at different folders

## What was done

On the branch `fix/manifests`.

- When two manifests of other projects, equally near, place one project at two folders that both hold it, `tcw validate` warns. It names both manifests, both folders, the one that is used, and where an entry settles it.
- The folder that is used is the same as before.

## Test result

The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6.

## What the plan or the spec got wrong

- The spec compared all manifests reached in passing. A nearer manifest deciding is a stated rule with a test, so only manifests at the same distance are compared.
- The spec sent the user to the manifest of the project that asks. With two that ask, that leads to an error. The warning names the active project's manifest.

## Records

Changed, as declared: `cli/validate-a-project`.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- A warning and not an error: which folder is used follows a rule, so a project that works today goes on working.
- Manifests that are further away are not compared.
