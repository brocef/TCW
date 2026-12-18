# Implement round 1 — Update the web app's development packages that have known vulnerabilities

Branch `fix/web-packages`, from `f32679899`. Answers no rejection: this is the
first round. A reviewer read the change before this round was written and
recommended a rejection; what it found is fixed here, and said below.

## What was done

1. **Package versions**, as the spec's Design 1 to 3 gives them: three lines of
   `package.json`, and `pnpm-lock.yaml`. The overrides used to lock versions
   were removed again; `minimatch` is the only one left, as before.
2. **The built page** came out the same, so `tcw/serve/dist` does not change.
3. **Changelog** entry, under Internal. No other documentation entry fires.
4. **TCW-251** holds the six advisories that are left.

No test was written: nothing behaves differently, and the check that was red
before and is green now is `pnpm audit` (12 problems, then none).

## Checks, on `ab9effee2`

- `pnpm audit`: "No known vulnerabilities found".
- `pnpm install --frozen-lockfile`: exit 0.
- `pnpm test`: 373 passed, as on main. `pnpm lint`, `pnpm typecheck` and
  `pnpm check:build`: exit 0.
- The end-to-end suite: 20 passed.
- Bare `pytest`: `10053 passed, 199 skipped in 1315.44s (0:21:55)`.
- The QA plan's scenarios 1 to 3, in a real browser: passed.
- The 25 versions that are new in the lock file: the newest are
  `@babel/generator` and `@babel/parser` 7.29.19, of 2026-12-11.
- `tcw validate`: 0 errors, 0 warnings.

Three statements of the spec were corrected after that commit, as the reviewer
asked. Nothing else changed.

## What the plan, the spec and the request got wrong

- The request did not name `ws`, which has a high vulnerability.
- The spec took "`pnpm audit` finds nothing" to mean that nothing is known, and
  the changelog said so. The audit reads GitHub's public database, which a
  project's own advisories reach late or never. The first choice of `ws` 8.23.1
  and `minimatch` 11.0.10 had such advisories. The advisories of every locked
  package's own repository were then read, and five more packages updated.

## Autonomous decisions

The owner asked for this to be done at once and without further questions.

- **Leaving request.** That instruction was taken as the decision to move the
  item on.
- **Versions at least a week old.** Several fixes came out on 2026-12-17 and 18. A
  bad release needs time to be noticed, and the problems they fix need hostile
  input, which these tools do not get here. So they wait, in TCW-251.
- **Dependabot's pull requests 90 and 91 are left open.** What they add beyond
  this fixes no vulnerability.
- **Advisors.** One independent reviewer was asked, twice. Its first answer is
  what changed the choice of versions.
