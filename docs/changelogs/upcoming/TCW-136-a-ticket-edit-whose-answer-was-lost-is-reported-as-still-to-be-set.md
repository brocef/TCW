## Fixed

- When Jira does not answer an edit during a rename or a move, that ticket is named as one that "may or may not have been set", and not as "still to be set" (TCW-136, `_set_item` in `tcw/work/jira/backend.py`).
