## Changed

- A `tcw-version` line in the user-wide configuration file is refused with "the user-wide file takes no version, since every TCW on this machine reads it; remove this line", not "a shared key; a personal file cannot set it" (TCW-150). It is still exit 1.
