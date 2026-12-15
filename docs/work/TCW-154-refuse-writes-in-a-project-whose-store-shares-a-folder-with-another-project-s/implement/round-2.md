# Implement round 2

Written by the coordinating session of the autonomous bug run on 2026-12-15, folding in two small gaps the review found (the review itself recommended accepting; these were noted as follow-ups, and are small enough to close here rather than file).

## What changed

- `tcw/work/jira/backend.py`: `JiraBackend.set_stage` (used by `advance` and `discard`) now calls `self._clear()` (the store-layer check, `require_clear`) before it reads or changes the ticket. Before, a move of a Jira ticket was guarded only by the dispatcher's check, so a command that declared the wrong stores could move a ticket in a project whose item folders share a folder.
- `tcw/work/jira/tickets.py`: `adopt` calls `backend._clear()` before its first change to the ticket (setting TCW Project and TCW Item). Before, the ticket was edited and only then did writing the item folder meet the check.
- `tests/work/jira/test_shared_store_store_layer.py`: two tests, with the dispatcher's check passing and the store layer's made to refuse: a ticket move exits 3 with the ticket's status unchanged; an adoption exits 3 with neither field set on the ticket and no folder written.

## Tests seen failing first

With the two code lines removed, both tests failed for the gap's reason: the move exited 0 (`spec`), and the adoption set both fields on the ticket.

## Checks

- `tests/work/jira`, `tests/test_shared_store_writes.py`, `tests/serve/test_shared_store_routes.py`: 911 passed, 2 skipped.
- Full suite: in the review round that follows.

## Not changed

- The review's third note (the test that keeps `exempt="migrate"` inside `tcw/migrate/` finds it by searching the source text, so an aliased call would slip past it) is left as it is: at run time any reason other than "migrate" is refused, and migrate today passes none.
- The refusal's wording differs from the spec's AC 1 quotation (`in project 'chi''s configuration`), which an existing test against possessives after a quoted name forbids (TCW-132); the code says `in the configuration of project 'chi' (<path>)`. Recorded in round 1; the meaning is unchanged.

## Autonomous decisions

- Fold the two store-layer gaps into this item rather than file them / decided without consulting, following the standing rule that small follow-ups found at review are fixed in the item; not significant.
