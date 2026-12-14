# Working on Callsign to local SDR

Read docs/requirements.md, docs/backend.md, GLOSSARY.md and the approved spec in docs/superpowers/specs before changing behavior. Use the commands in README.md. Keep the app runnable after each small change.

- Write a failing behavior test first, confirm the failure, implement the minimum change and refactor while green. Never suppress a failing test. Use deterministic fixtures in CI and disposable PostGIS for integration tests.
- Preserve strict Python and TypeScript checks. Run Ruff, Pyright, pytest, Svelte checks, ESLint, Prettier, Vitest, Playwright, the production build and review the diff before delivery.
- Keep Find receivers separate from Open SDR. Preserve keyboard order, accessible progress, privacy, receiver eligibility and the manual fallback. Do not store search data or send secrets to the browser.
- Only use reviewed receiver metadata and authorized APIs. Avoid charges, payment methods and automatic billing. Never publish, push or merge without user authorization.
