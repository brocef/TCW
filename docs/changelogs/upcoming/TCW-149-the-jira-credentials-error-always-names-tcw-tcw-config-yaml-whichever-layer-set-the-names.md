## Fixed

- The error for missing Jira credentials names the file or the override variable that set the names of the two variables, and not always `.tcw/tcw-config.yaml` (TCW-149, `missing_credentials` in `tcw/work/jira/client.py`, `JiraConfig.credentials_from`). `tcw migrate` names the 3.x project's own files.
