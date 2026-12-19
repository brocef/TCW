# Plan — Make pnpm prettify:check pass on a clean checkout, and stay passing

1. Run the check on a clean checkout of `main`.
2. The step in `.github/workflows/test.yml`.
3. The changelog. No release note: nothing changes for users.
4. Try an unformatted file, and read CI's run after the push.
