## Fixed

- An identifier with a mistyped project or namespace, such as `Demo.work/x` or `demo.wrok/x`, is refused with what is wrong with that part, and no longer with the advice to rename a folder (TCW-156). A folder named `has.dot`, typed as `has.dot/x`, no longer gets that advice from a command; `tcw validate` still gives it.
