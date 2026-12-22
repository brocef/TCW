## Fixed

- `tcw serve` sees a git remote or an `insteadOf` rule added to a related project's checkout at the next request, with no restart (TCW-168). `_repository_of` caches the git common directory for the life of the process and reads its `config` once for each command or request.
