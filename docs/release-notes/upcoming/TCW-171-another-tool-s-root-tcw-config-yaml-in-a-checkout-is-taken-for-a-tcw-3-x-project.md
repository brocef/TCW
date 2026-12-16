## Fixes

- Another program's file that happens to be called `tcw-config.yaml` is no
  longer mistaken for an old TCW 3.x project. TCW now counts such a file as a
  3.x project only when it names a project `id`, as every 3.x configuration
  did. Before, a folder holding one, such as a checkout of another repository
  or a subfolder of your project, was refused with advice to run
  `tcw migrate`, `tcw validate` told you to delete the file, and a file
  holding a list was reported as an unreadable `.tcw/tcw-config.yaml` that did
  not exist.
- A `tcw-config.yaml` in your working folder that cannot be read at all (not
  valid YAML, or not text) now stops the command with a message naming that
  file, so it is never passed over for a project further up.
