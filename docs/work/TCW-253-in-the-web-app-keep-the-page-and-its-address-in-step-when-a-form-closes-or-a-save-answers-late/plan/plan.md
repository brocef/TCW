# Plan — Keep the page and its address in step when a form closes or a save answers late

All code is in `web/client/src/ui/app.tsx`, all tests in `web/client/src/ui/app.test.tsx`.

## Steps

1. **Failing tests** for criteria 1 to 7, named `TCW-253 C<n>`, beside those of TCW-249, whose helpers they use. Each is read for why it fails.
2. **D1.** `enterCreate` keeps the selection. _Proof:_ the tests of criteria 1 to 4 and 7, and all others.
3. **D2.** Where `save` finds its page left, it reads the lists of taxonomy and capabilities again, and the entry shown with them. _Proof:_ the test of criterion 6.
4. **D3.** `lateWorkAnswer` keeps the answer when a form is open over its item, and the page uses it where it notices that the form has closed. _Proof:_ the test of criterion 5.
5. **The built app.** `pnpm run build` writes `tcw/serve/dist`, which the package ships. _Proof:_ `pnpm run check:build`.

The riskiest is step 2, since every later check of "is this page still the one shown" now sees the entry where it saw none. The tests of TCW-245 and TCW-249 cover those checks.

## Documentation

- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change]: one file each, named by the item's folder.
- No guide says what Cancel shows, so [Guide-Topic-Change] does not fire.

## Verification

- `pnpm run typecheck`, `pnpm run lint`, `pnpm test`, and `pnpm run test:e2e`, which CI does not run.
- The three cases by hand in a browser.
