## Added

- `tcw work list --sort created|priority|effort|title [--order asc|desc]` (TCW-50). The items a backend returned are ordered by `tcw/work/order.py`: those with no value for the key last, equal ones by identifier, children after their parent.
- `--limit N` on `tcw work list`, `tcw work tickets list`, and `list` and `search` of `tcw taxonomy` and `tcw capabilities` (TCW-50). It keeps the first N rows of each covered project (`tcw/limit.py`), and standard error gives a heading with the counts and the number of rows left out. Without these options the output is unchanged.
