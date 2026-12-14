# Delivery sequence

The approved [design](../specs/2026-12-13-callsign-to-local-sdr-design.md) governs execution. The user requested continuous implementation and one final handoff. The initial [listening plan](2026-12-13-01-listening.md) contains illustrative red/green examples. Current file names, commands and defaults live in the [project guide](../../../README.md).

- Prove frequency-first search and explicit opening through browser tests before using external receivers. Follow the [typed operations](../../../web/src/lib/search.graphql) and [schema](../../../services/gateway/schema.graphql).
- Validate the independent public directory, call sign resolution, capability filtering and links. Use the static path for Pages when the backend is unconfigured.
- Exercise scoring and propagation in the ranking service. Verify database migrations and daily coordination with disposable PostgreSQL and RabbitMQ.
- Run the checks, review the staged files, publish the public site and verify the deployed handoff. Keep deployment secrets and the prototype server private.

## Decisions during implementation

- Use a shared Dockerfile with separate processes and service names. The four services share a Python lockfile and one release revision.
- Use the reviewed directory until a bulk source explicitly permits redistribution. Keep search available without a hosted gateway.
- Use offline PyIRI reference data with a documented approximation for sky wave. See the [model assumptions](../../../services/ranking/MODEL.md). Treat propagation as experimental until listening tests validate it.
