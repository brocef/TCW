## Internal

- The web app's development packages no longer have known vulnerabilities (TCW-250): `vite` 7.3.7 → 7.3.8 (Dependabot alerts 105 and 106); `vitest` 5.0.1 → 5.0.5, which brings `@vitest/mocker` 5.0.5 (alerts 99 and 100); the `minimatch` override `^11.0.1` → `^11.0.10` (alerts 91 and 97, and GHSA-hqmv-qgp3-jx75); and, in the lock file alone, `cross-spawn` 7.0.6 → 7.1.2 (alerts 96, 101 and 102), `ws` 8.21.3 → 8.23.1 (GHSA-37g9-w4hg-h9qr) and `semver` 6.3.1 → 6.3.2 and 7.8.5 → 7.8.6 (GHSA-rfgr-cjwv-66j6).
