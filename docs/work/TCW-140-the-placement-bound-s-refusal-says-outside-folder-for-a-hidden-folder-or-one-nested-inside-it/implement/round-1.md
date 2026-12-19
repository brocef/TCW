# Implement round 1 — Say which part of the rule a refused clone location breaks

## What was done

1. `_bound_problem` in `tcw/provision.py` gives the reason, and the rule in full, about the place the rule is asked of.
2. The guide `docs/guide/multi-repo.md` shows the new words.
3. Tests, the changelog and the release note.

## Checks

- Against the code before the change, the tests of the reasons in `test_project_provision.py` and `test_fetch_project.py` fail.
- Bare `pytest`: `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- The QA plan by hand: every scenario passed.

## What the plan or the spec got wrong

- The plan showed the place a link leads to beside a reason about the link. The review found it; the message now names the link.
- A loop of links, a folder that may not be read and a path ending in `..` were all said to lead "through a folder that is not there". Each has its own words now.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog".
