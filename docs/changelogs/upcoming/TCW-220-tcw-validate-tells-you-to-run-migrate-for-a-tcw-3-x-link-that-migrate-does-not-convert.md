## Fixed

- `tcw migrate` rewrites a TCW 3.x Markdown link whose scheme is not in lower case, such as a link to `TCW://C/cli/x`, which `tcw validate` has called a 3.x reference to be fixed with `tcw migrate` since TCW-155 reads the scheme in any case; the new address is written with `tcw://` (TCW-220). `_LINK_RE_3X` (`tcw/migrate/legacy.py`) matches the scheme ignoring case, and `links_3x` parses each link with its scheme put in lower case, keeping `Link3.uri` as written. `parse_tcw_uri_3x` is unchanged.
