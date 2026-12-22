As a user, I can keep each of my project's terms and capabilities as one
file, `description.md`, with the object's fields as YAML front matter at its
top, instead of a state file beside it. I choose with the top-level
`record-layout` key of the project's `.tcw/tcw-config.yaml`:

- `state-file`, the default and TCW's layout before 4.3: the fields are in
  `tcw-taxonomy.yaml` or `tcw-capability.yaml`, and `description.md` holds the
  description alone.
- `front-matter`: `description.md` starts with a line that is exactly `---`,
  then the same YAML a state file would hold, `tcw-version` first, then a line
  that is exactly `---`; the description, when there is one, follows after
  one blank line.

```markdown
---
tcw-version: 4.3.0
name: Invoice
kind: Vocabulary
---

A bill sent to a customer.
```

Every command behaves the same under either value: `add`, `set`, `show`,
`list`, `search`, `rename`, `move`, `rm`, `reset`, overrides of inherited
objects, `tcw validate` and the web app read and write the object wherever its
fields are, and print the same output. Only the files differ: under
`front-matter`, `description.md` marks a folder as an object, and it is the object's one fixed file. A save of fields alone keeps the description as
written, line endings and all, and a save of the description keeps the
fields.

The setting is a shared key of the project's own file. A personal file or an
environment variable cannot set it, and a parent's value never reaches a
child: each project of a family is read by its own setting, so a family can
mix the two layouts. Work items always keep `tcw-work-item.yaml`.

An object kept in the other layout, or a folder holding both a state file and a
`description.md` with front matter, is reported by every command that reads it
as one it cannot read, naming the file and `tcw project convert-records`. Under
`front-matter`, a `description.md` with no front matter is reported the same
way. `tcw validate` reports front matter that does not parse, repeats a key, or
is not a mapping, at the file and the line in it, and `front-matter` set in a
file whose `tcw-version` is older than 4.3, which an older TCW would read as a
project with nothing in it.

A line that is exactly `---` inside a field's value, such as in a block
scalar, ends the front matter; write such a value quoted, or on a line of its
own with more text.
