## Fixes

- In the web app (`tcw serve`), creating a work item now shows the warnings
  the server returns, such as a parent or blocker in another project that
  this page does not check, or one that Jira shows no link for. Before, they
  were silently left out.
