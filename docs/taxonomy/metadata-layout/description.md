How a project keeps the metadata of its terms and capabilities (the name, kind,
status, links and every other field except the description), chosen by the
`record-layout` key of its own `.tcw/tcw-config.yaml`:

- `state-file`, the default: the fields are in a state file
  (`tcw-taxonomy.yaml` or `tcw-capability.yaml`) beside the object's `description.md`, which holds the description alone.
- `front-matter`: the fields are YAML front matter at the top of
  `description.md`, between a first line `---` and the next line `---`, and
  the description follows. The object is that one file.

It is a shared key: a personal file or an environment variable cannot set it,
and a parent's value never reaches a child, because it describes the project's
own files, which every person reads the same way. Each project of a family is
read by its own setting. Work items always keep `tcw-work-item.yaml`.
`tcw project convert-records` moves a project's terms and capabilities from one layout to the
other and then writes the setting.
