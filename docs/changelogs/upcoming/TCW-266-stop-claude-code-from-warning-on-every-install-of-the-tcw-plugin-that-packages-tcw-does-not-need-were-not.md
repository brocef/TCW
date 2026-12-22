## Changed

- `package.json` lists the web app's six packages under `devDependencies`, at the same versions (TCW-266). They are needed only to build it. Claude Code no longer warns about them, and Pi, which installs with `--omit=dev`, no longer downloads them.
