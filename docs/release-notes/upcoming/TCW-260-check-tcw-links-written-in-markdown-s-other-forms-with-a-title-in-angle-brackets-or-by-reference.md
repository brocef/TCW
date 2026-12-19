## Fixes

- `tcw validate` now checks `tcw://` links that have a title, that have the address in angle brackets, that are written as `<tcw://…>`, or that use a `[name]: tcw://…` line. It skipped them before, so you may see errors for links that were already broken. Renaming, moving and `tcw migrate` now update these links too.
- Renaming a term or a capability keeps the Windows line ends of the files it changes.
