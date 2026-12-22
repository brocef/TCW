## Added

- `tcw work list --sort created|priority|effort|title [--order asc|desc]` (TCW-50). The items a backend returned are ordered by `tcw/work/order.py`: those with no value for the key last, equal ones by identifier, children after their parent.
- `--limit N` on `tcw work list`, `tcw work tickets list`, and `list` and `search` of `tcw taxonomy` and `tcw capabilities` (TCW-50). It keeps the first N rows of each covered project (`tcw/limit.py`), and in a terminal a line above them on standard output says how many there are, as `gh` does it; a pipe and `--json` get the rows alone. Without these options the output is unchanged.
