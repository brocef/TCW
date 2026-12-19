# Implement round 1 — Name the place that set the Jira credentials' variable names

## What was done

On the branch `fix/lookup-messages`, with six other items.

- `JiraConfig.credentials_from` says what set each name. `load_config` fills it from the origins it already records, `tcw migrate` from the 3.x layers.
- `missing_credentials` in `tcw/work/jira/client.py` builds the message, and the fake Jira of the tests uses the same function.

New tests were run against the code before the change too, where the ones for this item fail.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13.

## What the plan or the spec got wrong

The first wording, "<VARIABLE>, which sets … and …", could be read as if the variable set both names. Found by hand; the variable's part is in brackets now, and the spec says so. A source scan took `add` on a set for a write to a store, so the message is built without one.

## Records

None changed, as the spec says.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
