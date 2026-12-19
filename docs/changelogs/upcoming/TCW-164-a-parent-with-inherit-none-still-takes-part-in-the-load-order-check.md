## Fixed

- A parent link with `inherit: none` no longer causes a load-order warning. When no order keeps every list of parents, the links that pass nothing are left out before the depth-first order is used (TCW-164, `_c3_passing` in `tcw/store/base.py`); a warning that remains names the conflict among the other links, and the one list to reorder counts as mended when they agree.
