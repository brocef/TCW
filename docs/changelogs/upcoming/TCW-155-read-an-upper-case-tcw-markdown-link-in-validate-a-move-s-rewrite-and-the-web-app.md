## Changed

- `tcw.ids.parse_address` and `tcw.ids.is_3x_address` read the `tcw://`
  scheme in any case (RFC 3986 section 3.1), through `has_scheme`; everything
  after the scheme is checked as before, so upper case in the project ID or
  namespace is still refused. `is_3x_address` matches `_THREE_X_ADDRESS`
  against the address with its scheme alone put in lower case, keeping the
  axis letter upper case. Every reader of an address (command input,
  `tcw -C`, store locations, `--into`, link resolution and the server's
  `/api/resolve`) therefore accepts `TCW://`, which it refused with
  `'TCW://…' is not a tcw:// address` before. `FullId.address()` and
  `FolderAddress.address()` still write `tcw://`.
- `tcw.ids.sort_input` no longer withholds the Design 1.6 rename hint for an
  address whose scheme is not lower case.

## Fixed

- `tcw.validate._LINK_RE` matches the scheme in any case, so
  `links_outside_code` yields a `](TCW://…)` link: `tcw validate` checks it,
  and `tcw.rewrite.rewrite_links` rewrites it on a rename or move, writing
  the new address in lower case.
- The web client's `Markdown` component selects the anchors to resolve with
  a new `tcwAnchors` helper, which compares the scheme in any case, instead
  of the case-sensitive selector `a[href^="tcw://"]`. The committed bundle in
  `tcw/serve/dist` is rebuilt.
