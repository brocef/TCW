## Keep each term and capability as one Markdown file

- A project can now keep each taxonomy entry and each capability as a single
  file, `description.md`, with the record's fields (its name, kind or status,
  links and so on) written as YAML front matter at the top, between two lines
  that are exactly `---`, and the description below:

  ```markdown
  ---
  tcw-version: 4.3.0
  name: Invoice
  kind: Vocabulary
  ---

  A bill sent to a customer.
  ```

  The choice is the new `record-layout` setting in `.tcw/tcw-config.yaml`:
  `state-file`, the default and how TCW has always kept records (the fields in
  `tcw-taxonomy.yaml` or `tcw-capability.yaml` beside `description.md`), or
  `front-matter`. Every command, `tcw validate` and the web app behave the
  same under either. Nothing changes for a project that does not set it, and
  work items always keep `tcw-work-item.yaml`.
- The setting can only be set in the project's shared `.tcw/tcw-config.yaml`,
  not in a personal file or an environment variable, and a parent project's
  value never applies to its children, so related projects can each use a
  different layout.
- The new command `tcw project convert-records --to front-matter` (or
  `--to state-file`) converts every term and capability of the project and
  then sets `record-layout`. `--dry-run` shows what it would do. It checks
  everything before changing anything, and refuses, naming each file, when
  something would not convert cleanly. If it stops part way, run it again to
  finish. Change the layout with this command rather than by editing the
  setting, which converts nothing.
- Converting to `front-matter` sets the `tcw-version` in
  `.tcw/tcw-config.yaml` to the version you are running, so a TCW older than
  4.3, which would not find the records, refuses the project and says to
  upgrade. Everyone working on the project needs TCW 4.3 or later afterwards.
- `tcw validate` reports front matter that is not valid YAML, at the file and
  line; a record kept in the layout the project does not use; a record left
  half converted; and `record-layout: front-matter` set by hand in a file
  whose `tcw-version` is older than 4.3.
- In the `front-matter` layout, a line that is exactly `---` inside a field's
  value (only possible in a value written over several lines) ends the front
  matter early. Quote such a value.
