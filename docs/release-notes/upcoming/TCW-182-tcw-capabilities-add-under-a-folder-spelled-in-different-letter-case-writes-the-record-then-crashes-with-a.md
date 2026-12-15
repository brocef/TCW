## Fixes

- Adding a capability or a taxonomy term under a folder typed in other letter
  case, such as `tcw capabilities add auth/login` when the folder is `Auth`,
  is now refused, naming the folder as it is spelled, and writes nothing.
  Before, on macOS it wrote the capability into the existing folder and then
  stopped with a Python error, and on Linux it made a second folder whose name
  differed only in letter case.
