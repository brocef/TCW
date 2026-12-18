## Fixes

- When a parent project is not on your machine, `tcw capabilities list --scope down --project <child>` now lists the child project's entries, with a warning. Before, the list was empty. The same holds for `search`, `show`, `tcw taxonomy` and the web app. Without `--project`, these wider views still stop and name the missing project.
