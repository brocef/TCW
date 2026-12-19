## Fixed

- `tcw validate`, a rename or move, and `tcw migrate` find a `tcw://` link in every form Markdown has: with a title, with the address in angle brackets or between spaces, as `<tcw://…>`, and as a `[name]: tcw://…` definition. They read only `[text](tcw://…)` before (TCW-260, `find_links` in the new `tcw/links.py`, which replaces `_LINK_RE` and `_LINK_RE_3X`).
