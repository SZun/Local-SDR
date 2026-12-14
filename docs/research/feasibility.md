# Technical feasibility report • December 13, 2026

**Proceed with a limited integration trial.** The search, review and explicit Open SDR flow is credible. The main release risk is obtaining reliable receiver data with permission to fetch, check and republish it. No source reviewed establishes all three rights worldwide. A free deployment is plausible for occasional use. No hosted benchmark yet establishes five-second searches or unattended recovery.

## Evidence and decisions

| Investigation | What worked | What remains |
|---|---|---|
| [Station location](callsigns.md) | Two services agreed on a US club grid. Direct HTTPS HamDB calls also returned Canadian and German grids. | Coverage gaps and registered-location error. Require manual grid correction. Use the versioned TLS endpoint. |
| [Receiver matrix](receivers.md) | Chrome displayed requested frequencies on all three network families. WebSDR confirmed USB on two sites. A busy OpenWebRX+ site exposed a real failure mode. | Validate rights before distributing any directory. Test other modes, playback gestures, full receivers, tab reuse, and actual audibility. |
| [Prediction](propagation.md) | Eight synthetic ground-wave paths took 41.47 ms at p95 in fresh local Python processes. Solar feeds responded. | Validate sky-wave model, data rights, 160 m, model assumptions and actual listening outcomes before presenting predicted quality. |
| [Deployment comparison](hosting.md) | Railway Free, Neon and CloudAMQP document no-card options. | Test co-deployment, actual quotas, ports, sleep and recovery. No accounts, credentials or hosted trials were used. |
| Live availability | A temporary local GraphQL WebSocket test delivered two updates without caching results. | Receiver status data may be absent or stale. Test the rendered UI, hosted transport, cancellation, reconnect and data freshness. |

## Proposed trial

1. Keep the SvelteKit application and last validated, redistributable directory on GitHub Pages. Use one free Railway deployment for four separate FastAPI services under the agreed co-deployment fallback. Test memory before selecting the host. Four separate services exceed [Railway Free](https://docs.railway.com/pricing/free-plan)'s three-service limit. Test [Neon PostGIS](https://neon.com/docs/extensions/postgis) for proximity and daily refresh coordination.
2. Keep [CloudAMQP RabbitMQ](https://www.cloudamqp.com/plans/) for background tasks. Its free broker can disappear after two inactive months. Allow search and daily refresh to operate without it. Avoid a persistent connection that consumes hosting credits while idle. Verify actual AMQPS and worker behavior before release.
3. On the first open each America/Chicago day, serve the existing snapshot and request a refresh without search variables. Reserve the day transactionally with a retryable lease. Dispatch a fixed, rate-limited [GitHub Actions workflow](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event) from the server. Keep write credentials private. Validate per-source updates and retain previous good data on failure. [Scheduled workflows](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows) alone cannot enforce refresh on use and can stop after 60 days of public repository inactivity.
4. Resolve the grid on Find receivers. Shortlist compatible stations, bound provider requests and compare the full scoring formula against its fallback on the same candidates. Stream real status changes for the reviewed candidates. Keep a stable explicit selection. Show an accessible progress bar with status text and indeterminate progress while total work is unknown. Open only on user confirmation.
5. Benchmark warm and idle-start time from Find receivers to reviewable results against five seconds, excluding human review and third-party load time. Validate Chrome and Edge on Windows and macOS. Include missing grid, all full, stale status, failed broker, rolling provider failures and simultaneous first visits. Verify listening with the user at the end.

## GraphQL compatibility probe

A disposable Python 3.12 environment ran FastAPI 0.168.0 and Strawberry 0.345.4 on loopback. A Node 24 client used Apollo Client 4.3.11, graphql-ws 6.5.0, Svelte 5.61.0 and the installed [Apollo Runes](https://apollo-runes-docs.vercel.app/guide/installation.html) 1.0.2 subscription class directly. The package declares Svelte 5 and Apollo Client 4 peers. The probe did not compile a Svelte component or test public package exports through Vite.

The client asserted two synthetic slot counts in order, 3 then 0, with an empty Apollo cache under the [no-cache policy](https://www.apollographql.com/docs/react/caching/advanced-topics). With the server absent the assertion failed on an empty sequence. With the server running it passed, and the server recorded an accepted WebSocket. Treat completion before any update as unknown availability. Test a [Strawberry subscription](https://strawberry.rocks/docs/general/subscriptions) through the complete app before committing to this library.

## Scope

Research only. No production code, provider registrations, publication or use of paid services. The Docker daemon was unavailable. PostgreSQL, RabbitMQ, CI deployment, a complete propagation model and end-to-end receiver audio have not been exercised together. Do not treat isolated local timings as a hosted performance result.
