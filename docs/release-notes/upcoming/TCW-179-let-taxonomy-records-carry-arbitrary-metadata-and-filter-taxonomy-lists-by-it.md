## Labels on taxonomy entries

Taxonomy entries can carry **labels**: key and value pairs, such as
`audience: public` or `tier: core`, that TCW stores, shows and filters on but
gives no meaning. Your project decides what they mean. One use is showing
readers outside the team only the product terms, leaving out internal
technical ones.

- `tcw taxonomy add <name> --label K=V` labels a new entry.
- The new command `tcw taxonomy set <path> --label K=V` changes an entry's
  labels; `--label K=` clears one. On an entry your project inherits, it
  writes your project's override, holding only the labels, and the parent's
  file is not changed.
- `tcw taxonomy list` and `tcw taxonomy search` take `--label K=V`,
  `--label K!=V`, or `--label K` (any value). The same key twice keeps an
  entry with either value; different keys must all match.
- Inherited labels combine key by key: a parent's labels hold unless your own
  entry at the same path changes or clears that key.
- `tcw validate` reports a label that is not lowercase words, is empty, spans
  lines, or is a value YAML does not read as text, and says to quote it.
- The web viewer shows an entry's labels, edits them on your project's own
  entries, and filters the taxonomy tree by them.

Every taxonomy record in `--json` output now carries `labels` (`{}` when there
are none). Under `--scope down` or `all`, a row holding more than one
project's entry also carries `labels-by-project`, each project's labels for
it. The JSON `schema` stays 2: these are added keys, and nothing was removed
or renamed.

**Mixing versions.** A TCW older than 4.2 refuses an entry file this version
created, and says to upgrade. An entry that already existed and was only
relabelled keeps its older version line, so an older TCW still reads it, but
without its labels, and says nothing about it. Upgrade every project in a
family together if you use labels.
