How a project keeps the fields of its terms and capabilities, chosen by the
top-level `record-layout` key of its own `.tcw/tcw-config.yaml`:

- `state-file`, the default: the fields are in a state file
  (`tcw-taxonomy.yaml` or `tcw-capability.yaml`) beside the record's
  `description.md`, which holds the description alone.
- `front-matter`: the fields are YAML front matter at the top of
  `description.md`, between a first line `---` and the next line `---`, and
  the description follows. The record is that one file.

It is a shared key: a personal file or an environment variable cannot set it,
and a parent's value never reaches a child, because it describes the project's
own files, which every person reads the same way. Each project of a family is
read by its own setting. Work items always keep `tcw-work-item.yaml`.
`tcw project convert-records` moves a project's records from one layout to the
other and then writes the setting.
