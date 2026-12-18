## Fixed

- `tcw taxonomy` and `tcw capabilities` `list`, `search` and `show` with `--scope down --project <id>` give that project's own entries when something it inherits is missing, each from its own declaration alone, marked `partial`, with a warning (TCW-248). They called the project unavailable, and `list` printed nothing. The web app's list and page do the same.

## Documentation

- UC-6 no longer contradicts itself: it says why `--scope up`, `down` and `all` stop with exit 7 when the missing project is one the active project inherits from, and what still works. The guides and the two skills say the same.
