---
verdict: accepted
judges: 1
---

# Review round 1 — The migration guide's install step should say to check which tcw runs when two installs exist

**Who reviewed.** A read-only reviewer that did not write the text. It checked each text against the code, and tried 322 families of projects and the two installs. The session that wrote the code wrote this round.

## Acceptance criteria

1 and 2. Met: read in the guide.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. No other entry's trigger fires: nothing in the code changes, so there is no changelog entry and no release note.

## Findings

- **Accepted.** `where tcw` lists nothing in PowerShell, where `where` is another command. The guide says `where.exe tcw` now, which works there and in Command Prompt.
- **Accepted.** pip and pipx can use one folder. Then only one `tcw` is listed, the old one keeps its place, and removing it leaves none. The guide now says to run `pipx reinstall tcw-cli` after it. Tried with a pipx folder of its own: 3.0.2 ran until the old file was removed, and 4.4.2 after the reinstall.
- The reviewer rejected the item for these two. The session that wrote the text checked the corrections itself.
