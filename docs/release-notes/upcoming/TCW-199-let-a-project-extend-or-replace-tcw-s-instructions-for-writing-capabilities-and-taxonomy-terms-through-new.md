## Improvements

- **Your own rules for writing capabilities and taxonomy terms.** A project
  can now add to, or replace, TCW's instructions for how a capability record
  or a taxonomy term is worded, in the same way it already can for creating a
  work item: set `capabilities.procedures.create` or
  `taxonomy.procedures.create` in its configuration, usually to keep TCW's text
  and add a file of its own. `tcw capabilities procedure create` and
  `tcw taxonomy procedure create` print the result. Two new skills,
  `capabilities-create` and `taxonomy-create`, read them whenever an agent
  writes a record, and keep fixed the few rules that protect the records
  themselves, such as what each status means.
