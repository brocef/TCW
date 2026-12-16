## Fixes

- A TCW address may now have its scheme written in upper or mixed case, such
  as `TCW://app.capabilities/cli/x`, wherever `tcw://` works: in a command,
  after `tcw -C`, as a store's location in `.tcw/tcw-config.yaml`, and in a
  Markdown link. Before, a command or store location written that way was
  refused, and such a link was ignored: `tcw validate` did not check it, a
  rename or move left it pointing at the old name, and the web app
  (`tcw serve`) did not follow it.
- TCW always writes the scheme as `tcw://`, so a link that a rename or move
  rewrites comes out in lower case, whichever case it was written in.
- A project holding an upper-case link that names nothing now fails
  `tcw validate`, as the same link written `tcw://` always has.
