## Fixed

- Web viewer: the page's error line now records which read set it
  (`TLoadError` in `web/client/src/ui/app.tsx`: the message, and the page key
  of the entry whose failed read set it, or `null` for a list, board or
  project read). A listed term's or capability's successful read clears an
  error its own earlier failed read set, so its page is shown instead of
  "Failed to load" staying until Retry. An entry's read, successful or not,
  never clears or replaces an error a list, board or project read set, and
  one entry's success leaves another entry's error in place.
