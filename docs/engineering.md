# Engineering decisions

## Application and hosting (56–70)

- Use Svelte 5, SvelteKit, strict TypeScript, Vite, pnpm and Tailwind CSS. Prefer native controls and accessible headless components. Justify added dependencies.
- Use a third-party Svelte 5 integration for Apollo Client. Evaluate Apollo Runes with typed operations and subscriptions. Run the search only on Find receivers and launch only on Open SDR. Use the [no-cache fetch policy](https://www.apollographql.com/docs/react/caching/advanced-topics) for location, recommendation and live availability results. Keep active tuning and alternatives in transient Svelte state for Try Next Receiver. Never persist Apollo state or search data.
- Publish a static site on GitHub Pages through GitHub Actions. Use separate GitHub Actions workflows for site deployment and directory updates. The first visit globally each America/Chicago calendar day triggers a background refresh. Show the previous snapshot and its age immediately, even after months of inactivity. Design for long periods without maintenance. Separate directory freshness from current availability. See [backend decisions](backend.md).
- Build our own FastAPI microservices with GraphQL, SQLAlchemy and PostgreSQL from the first increment. Select a free host after verification. Keep secrets in server or build environments. No paid plans, payment cards or automatic charges.

## Integrations and interface (71–94)

- Use a separate module per SDR network behind a common interface for discovery, capability and status checks, and tuning links. Compare all three named providers before implementation. Tests must cover partial failures.
- Map library remains open. Bundled geography and permitted free tiles are both acceptable. Prototype after feasibility research. Verify the interactive prototype internally.

## Verification (95–103)

- Use strict red-green-refactor TDD. Vitest covers domain behavior with a 90% branch coverage target for core logic. Playwright covers browser flows. Use deterministic fixtures in CI and keep live integration checks separate.
- Verify Chrome and Edge on Windows and macOS. Target WCAG 2.2 AA with automated checks and manual keyboard testing. Defer map loading and measure launch separately from remote playback.
- Use ESLint, Prettier, pre-commit checks, type checks, production builds and dependency vulnerability checks.

## Delivery and workflow (104–114)

- Personal public GitHub repository. MIT is the default for original code. Track dataset and asset terms separately.
- Direct work on main. Run checks on pushes and pull requests. Deploy passing main builds via Actions. Group Dependabot updates and disable automatic merges.
- Maintain AGENTS.md, README, glossary, design, architecture, research, testing and decision records as content becomes available.
- Research feasibility, agree on design, prototype, then implement in tested increments. Cover lookup, multi-provider discovery, ranking, tuning, failover, map and preferences. Verify accessibility and browser behavior before delivery. The user will test at the end without intermediate milestone reviews.


## Delivery scope (115–141, 201–220)

- Compare community sources including HamDB, HamQTH and Callook for grid resolution. No operator profile or query history. Keep location resolution internal to the receiver search.
- Public repository creation, implementation push, Actions configuration and Pages deployment are authorized after verification. Use the personal GitHub account and retain the project name.
