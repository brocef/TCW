## Internal

- Web viewer dependencies: `react` and `react-dom` move from 19.1.1 to 19.3.1,
  and `react-router` from 7.18.4 to 7.18.5. The committed bundle in
  `tcw/serve/dist` is rebuilt to match.
- Web development dependencies: `vitest` moves from 4.1.12 to 5.0.1,
  `@playwright/test` from 1.55.1 to 1.65.2, `@eslint/js` from 9.35.0 to 9.39.5,
  `typescript-eslint` from 8.42.0 to 8.74.0, `eslint-plugin-react-refresh` from
  0.4.20 to 0.5.8, `globals` from 16.3.0 to 17.12.0, `@testing-library/react`
  from 16.3.0 to 16.3.3, `@types/react` from 19.1.12 to 19.3.3,
  `@types/react-dom` from 19.1.9 to 19.3.0, and `prettier` from ^3.9.9 to
  ^3.10.2.
- `eslint-plugin-react-hooks` stays at 5.2.0. Version 7 adds two rules,
  `set-state-in-effect` and `refs`, that report 13 places in the web client,
  and changing those is a code change of its own rather than part of an update.
- GitHub Actions: `actions/checkout` v4 to v7, `actions/setup-python` v5 to v7,
  `actions/setup-node` v4 to v7, and `pnpm/action-setup` v4 to v6, in both the
  test and release workflows.
