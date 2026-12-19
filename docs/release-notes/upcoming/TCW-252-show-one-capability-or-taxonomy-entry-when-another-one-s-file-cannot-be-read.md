## Fixes

- `tcw capabilities show` and `tcw capabilities set` now work on one capability when another capability's file is broken, for example by a merge conflict. Before, both stopped with the other file's error, and `set` did so after it had saved your change. `tcw capabilities list` still stops and names the broken file. In the web app, the page of a taxonomy entry or capability opens from its address when the list beside it cannot be read.
