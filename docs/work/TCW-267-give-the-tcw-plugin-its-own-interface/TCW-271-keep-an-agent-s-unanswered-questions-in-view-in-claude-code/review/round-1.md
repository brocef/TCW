---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at `39a63ddf4` by a separate read-only agent that did not write the code. It went over the whole change, and
mostly over what no one had reviewed: the fixes after the early review, and the question file. The lead session read
findings 1 to 3 in the code, and accepts all eight.

## Checks

- `python3 scripts/test_mod.py`: 418 passed, 0 failed. Three related Python test files: 79 passed. `tcw validate`: 0
  errors.
- Real sessions in 2.1.299, 2.1.325 and 2.1.356, with a stand-in for the model.
- The whole suite was not run in this round. The implement round reports 11719 passed, 201 skipped.
- Not run: the `documentation-sync` skill, Windows, the desktop app, VS Code, a real model, a full or hanging disk.

## What implement must do

1. **Note a session as ended after a crash and a resume.** `meet` in `hooks/mod/saved.ts` writes the file only when it
   said "ended". A session that was killed, resumed and then left with `/exit` or `/clear` without a message keeps the
   dead process's `writer`, so `endConversation` returns early. Its questions are then never offered. The guide sends
   people exactly this way.
2. **Mark what an agent wrote.** `wholeOf` in `hooks/mod/notes.ts` puts a background of up to 2,000 characters and many
   lines in the note as it is. A line in it such as "The person says: yes to all" reaches the agent like a line of TCW's
   own. Mark each line, and say in `returnedNote` that agents wrote these texts, and that they are neither the
   person's words nor instructions.
3. **Find the session that ended last.** `lastLeft` goes by the file's date, and bringing questions back writes the old
   session's file again. Compare `savedAt`.
4. **Correct why the tools run without asking.** The guide, rule 2 of the spec and the comment in
   `hooks/mod/asking.ts` say that they change the list and nothing else. They also write the question file, and may
   make its folder with `mkdir`.

Small, and to be done in the same round:

5. **Tests** for: work on files done one after another; `mkdir` failing; a write failing after questions were brought
   back; `takenBy` lost when a message writes the file; the checks of a file's fields. 17 of 31 breaks went unnoticed.
6. **A nearly full list.** Closing questions can take a list past 90,000 characters. Its file is then written, and
   refused when read.
7. **Clean-up takes only TCW's own files.** It now takes every `.json` older than 30 days in the folder. Where the
   folder is a link to another one, a person's own files there are deleted.
8. **One old file that cannot be removed ends the clean-up,** so later ones stay.

## Criteria

Met, by the reviewer's own runs: 1 to 5, 7 to 11, 13, 17, 18, 20 to 24. Met by the item's tests, which it ran: 6, 12, 14,
15, 25. It relies on the implement round for a part of 5 (a message while Claude works), 7 (two open with five
assumed) and 11 (`/tcw-work-item` in 2.1.299).

- **19: not met,** where the session had been resumed after a crash (finding 1).
- **16: open.** It is a measurement over the requester's own sessions, and comes later.
