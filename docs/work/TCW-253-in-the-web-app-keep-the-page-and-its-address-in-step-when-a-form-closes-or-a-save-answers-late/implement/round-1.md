# Implement round 1 — In the web app, keep the page and its address in step when a form closes or a save answers late

## What was done

On the branch `fix/form-address`.

- A form for a new entry belongs to the address it was opened on. Back, Cancel and a change of scope show what the address names.
- What a save answers while a form is open over it is kept, and shown however that form closes.
- A save that answers on another page reads the lists of entries again.

## Test result

The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6.

The web app: 415 tests, the type check, the lint, 27 end-to-end tests and the check of the committed build all pass.

## What the plan or the spec got wrong

- The first version showed the kept answer on Cancel only. A click on the item's own row closes the form too, and lost it. It is now applied wherever the page notices that the form is closed.
- Since TCW-245, a save that answered late under the same scope read nothing again. Found by the new tests and mended.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- A form for a new entry keeps the address of the page it was opened on, and gets none of its own: an address that nobody can open later would be worse than none.
