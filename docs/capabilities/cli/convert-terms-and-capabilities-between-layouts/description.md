As a user, I can move every term and capability of my project from one [layout](tcw://tcw.taxonomy/metadata-layout) to the other with `tcw project convert-records --to front-matter` or
`--to state-file`, and the command then sets `record-layout` in
`.tcw/tcw-config.yaml`. It converts the project's own taxonomy and
capabilities stores, wherever their paths put them; it never touches a parent,
a child or a work item.

**The fields are moved as written.** Comments, quoting, key order and the
`tcw-version` line move unchanged between the state file and the front matter,
and the description keeps its line endings, so converting there and back
gives the same files, except that an object with no `description.md` gains an
empty one and a state file without a final newline gains one.

**It reads everything before it writes anything**, and refuses, changing
nothing and naming each file, when:

- an object cannot be read: its YAML does not parse, or its `tcw-version` is
  one this TCW cannot read;
- a store, or a folder inside one where an object may be, may not be read by me;
- towards front matter, a state file holds a line that is only `---` or
  `...`, which would end the front matter early;
- towards front matter, the store's root or a folder that is not an object holds a `description.md`, which would make it an object;
- under `front-matter`, a `description.md` has no front matter;
- a folder holds both a state file and front matter that say different
  things;
- a file of an object to convert is a symbolic link, or is spelled in other
  letter case, such as `Description.md`;
- `.tcw/tcw-config.yaml` cannot be written, or cannot be edited without
  rewriting it.

**A run that stops part-way is finished by running it again.** It stops when a
file cannot be written, and when one was edited after the run read it, which it
leaves as edited. Each object is converted on its own, its new file written before the old one is removed, and
the setting is written last; a folder caught between the two steps holds both
files with the same fields, which every command reports as half converted and
the next run finishes. `tcw project convert-records` with no `--to` converts
to the layout the setting already names, which also finishes a setting
changed by hand.

**Towards front matter it records the version that reads it.** When the
project's `tcw-version` is older than 4.3, it is set to the running TCW's, so
that an older TCW refuses the project, naming the version to upgrade to,
rather than finding nothing in it. It is never set back.

It prints nothing on standard output; each file it writes or removes, then
`converted <n> records to <layout>`, goes to standard error. `--dry-run` prints
the same lines prefixed `would` and changes nothing. With nothing to convert it
says so and exits 0.
